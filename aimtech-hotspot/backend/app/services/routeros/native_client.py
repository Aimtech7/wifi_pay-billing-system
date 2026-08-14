import asyncio
import hashlib
from typing import Dict, Any, List, Optional
from app.core.logging import logger
from app.services.routeros.base import RouterOSClient, RouterOSException

def encode_length(length: int) -> bytes:
    """Encodes integer length into RouterOS API length byte prefix."""
    if length < 0x80:
        return bytes([length])
    elif length < 0x4000:
        return bytes([(length >> 8) | 0x80, length & 0xFF])
    elif length < 0x200000:
        return bytes([(length >> 16) | 0xC0, (length >> 8) & 0xFF, length & 0xFF])
    elif length < 0x10000000:
        return bytes([(length >> 24) | 0xE0, (length >> 16) & 0xFF, (length >> 8) & 0xFF, length & 0xFF])
    else:
        return bytes([0xF0, (length >> 24) & 0xFF, (length >> 16) & 0xFF, (length >> 8) & 0xFF, length & 0xFF])

async def decode_length(reader: asyncio.StreamReader) -> int:
    """Decodes RouterOS API length byte prefix from StreamReader."""
    b = await reader.readexactly(1)
    b1 = b[0]
    if b1 & 0x80 == 0:
        return b1
    elif b1 & 0xC0 == 0x80:
        b2 = (await reader.readexactly(1))[0]
        return ((b1 & 0x3F) << 8) | b2
    elif b1 & 0xE0 == 0xC0:
        b2, b3 = await reader.readexactly(2)
        return ((b1 & 0x1F) << 16) | (b2 << 8) | b3
    elif b1 & 0xF0 == 0xE0:
        b2, b3, b4 = await reader.readexactly(3)
        return ((b1 & 0x0F) << 24) | (b2 << 16) | (b3 << 8) | b4
    elif b1 & 0xF8 == 0xF0:
        b2, b3, b4, b5 = await reader.readexactly(4)
        return (b2 << 24) | (b3 << 16) | (b4 << 8) | b5
    return 0

class RouterOSNativeClient(RouterOSClient):
    """RouterOS Native API Client using asyncio streams socket communication (Port 8728 / 8729)."""

    def __init__(self, host: str, port: int = 8728, username: str = "admin", password: str = "", use_ssl: bool = False, timeout: int = 10):
        super().__init__(host, port, username, password, use_ssl, timeout)
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None

    async def connect(self) -> bool:
        """Connects via asyncio streams socket and performs RouterOS API authentication."""
        try:
            connect_coro = asyncio.open_connection(self.host, self.port, ssl=self.use_ssl)
            self._reader, self._writer = await asyncio.wait_for(connect_coro, timeout=self.timeout)

            # Modern RouterOS v7 plaintext login (/login name=... password=...)
            reply = await self._send_sentence(["/login", f"=name={self.username}", f"=password={self.password}"])

            if any(word == "!done" for sentence in reply for word in sentence):
                logger.info(f"[ROUTEROS NATIVE] Connected & authenticated to {self.host}:{self.port}")
                return True

            # Fallback to RouterOS v6 Challenge-Response Login if challenge returned
            challenge_word = None
            for sentence in reply:
                for word in sentence:
                    if word.startswith("=ret="):
                        challenge_word = word[5:]

            if challenge_word:
                chal = bytes.fromhex(challenge_word)
                md = hashlib.md5(b"\x00" + self.password.encode("utf-8") + chal).hexdigest()
                resp = await self._send_sentence(["/login", f"=name={self.username}", f"=response=00{md}"])
                if any(word == "!done" for sentence in resp for word in sentence):
                    logger.info(f"[ROUTEROS NATIVE] Challenge-response login success to {self.host}:{self.port}")
                    return True

            raise RouterOSException("RouterOS Native API authentication rejected", code="AUTH_FAILED")
        except Exception as e:
            await self.close()
            logger.error(f"[ROUTEROS NATIVE] Connection failed to {self.host}:{self.port}: {str(e)}")
            raise RouterOSException(f"Failed to connect to RouterOS Native API: {str(e)}", code="CONNECTION_FAILED") from e

    async def close(self) -> None:
        if self._writer:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
            self._writer = None
            self._reader = None

    async def _send_sentence(self, sentence: List[str]) -> List[List[str]]:
        if not self._writer or not self._reader:
            raise RouterOSException("RouterOS socket connection not open", code="NOT_CONNECTED")

        # Write words
        for word in sentence:
            encoded_word = word.encode("utf-8")
            self._writer.write(encode_length(len(encoded_word)) + encoded_word)
        self._writer.write(b"\x00")  # End of sentence
        await self._writer.drain()

        # Read replies until !done
        reply_sentences: List[List[str]] = []
        while True:
            current_sentence: List[str] = []
            while True:
                length = await decode_length(self._reader)
                if length == 0:
                    break
                word_bytes = await self._reader.readexactly(length)
                current_sentence.append(word_bytes.decode("utf-8", errors="replace"))

            if current_sentence:
                reply_sentences.append(current_sentence)
                if current_sentence[0] == "!done":
                    break
                elif current_sentence[0] == "!trap":
                    msg = " ".join([w for w in current_sentence if w.startswith("=message=")])
                    raise RouterOSException(f"RouterOS Native API Error: {msg or current_sentence}", code="API_ERROR")

        return reply_sentences

    def _parse_reply_to_dicts(self, reply: List[List[str]]) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for sentence in reply:
            if sentence and sentence[0] == "!re":
                item: Dict[str, Any] = {}
                for word in sentence[1:]:
                    if word.startswith("="):
                        parts = word[1:].split("=", 1)
                        if len(parts) == 2:
                            item[parts[0]] = parts[1]
                results.append(item)
        return results

    async def get_system_resource(self) -> Dict[str, Any]:
        reply = await self._send_sentence(["/system/resource/print"])
        items = self._parse_reply_to_dicts(reply)
        return items[0] if items else {}

    async def get_system_identity(self) -> Dict[str, Any]:
        reply = await self._send_sentence(["/system/identity/print"])
        items = self._parse_reply_to_dicts(reply)
        return items[0] if items else {"name": "RouterOS"}

    async def get_hotspot_users(self) -> List[Dict[str, Any]]:
        reply = await self._send_sentence(["/ip/hotspot/user/print"])
        return self._parse_reply_to_dicts(reply)

    async def get_hotspot_user_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        users = await self.get_hotspot_users()
        for u in users:
            if u.get("name") == name:
                return u
        return None

    async def create_hotspot_user(
        self,
        name: str,
        password: str,
        profile: str,
        limit_uptime: Optional[str] = None,
        limit_bytes_total: Optional[int] = None,
        mac_address: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        existing = await self.get_hotspot_user_by_name(name)
        cmd_words = ["/ip/hotspot/user/add" if not existing else "/ip/hotspot/user/set"]
        if existing:
            cmd_words.append(f"=.id={existing.get('.id')}")

        cmd_words.extend([f"=name={name}", f"=password={password}", f"=profile={profile}"])
        if limit_uptime:
            cmd_words.append(f"=limit-uptime={limit_uptime}")
        if limit_bytes_total is not None and limit_bytes_total > 0:
            cmd_words.append(f"=limit-bytes-total={limit_bytes_total}")
        if mac_address:
            cmd_words.append(f"=mac-address={mac_address}")
        if comment:
            cmd_words.append(f"=comment={comment}")

        await self._send_sentence(cmd_words)
        logger.info(f"[ROUTEROS NATIVE] HotSpot user '{name}' configured with profile '{profile}'")
        return {"name": name, "profile": profile}

    async def update_hotspot_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        cmd_words = ["/ip/hotspot/user/set", f"=.id={user_id}"]
        for k, v in updates.items():
            cmd_words.append(f"={k}={v}")
        await self._send_sentence(cmd_words)
        return updates

    async def remove_hotspot_user(self, user_id: str) -> bool:
        await self._send_sentence(["/ip/hotspot/user/remove", f"=.id={user_id}"])
        logger.info(f"[ROUTEROS NATIVE] Removed HotSpot user (.id={user_id})")
        return True

    async def get_hotspot_profiles(self) -> List[Dict[str, Any]]:
        reply = await self._send_sentence(["/ip/hotspot/user/profile/print"])
        return self._parse_reply_to_dicts(reply)

    async def ensure_hotspot_profile(
        self,
        name: str,
        rate_limit: Optional[str] = None,
        shared_users: int = 1
    ) -> Dict[str, Any]:
        profiles = await self.get_hotspot_profiles()
        existing = next((p for p in profiles if p.get("name") == name), None)
        cmd_words = ["/ip/hotspot/user/profile/add" if not existing else "/ip/hotspot/user/profile/set"]
        if existing:
            cmd_words.append(f"=.id={existing.get('.id')}")
        cmd_words.extend([f"=name={name}", f"=shared-users={shared_users}"])
        if rate_limit:
            cmd_words.append(f"=rate-limit={rate_limit}")

        await self._send_sentence(cmd_words)
        logger.info(f"[ROUTEROS NATIVE] HotSpot profile '{name}' configured (rate-limit: {rate_limit})")
        return {"name": name, "rate-limit": rate_limit}

    async def get_active_sessions(self) -> List[Dict[str, Any]]:
        reply = await self._send_sentence(["/ip/hotspot/active/print"])
        return self._parse_reply_to_dicts(reply)

    async def remove_active_session(self, session_id: str) -> bool:
        await self._send_sentence(["/ip/hotspot/active/remove", f"=.id={session_id}"])
        logger.info(f"[ROUTEROS NATIVE] Removed active session (.id={session_id})")
        return True
