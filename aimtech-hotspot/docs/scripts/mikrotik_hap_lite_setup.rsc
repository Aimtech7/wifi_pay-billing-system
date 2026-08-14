# ==============================================================================
# AIMTECH WiFiPay — MikroTik hAP lite (RouterOS v7) Setup Script
# Target Device: MikroTik RB941-2nD (hAP lite) / RouterOS v7.x
# Description: Automated configuration for Hotspot, REST API, & Security
# DO NOT EXECUTE AUTOMATICALLY IN PRODUCTION WITHOUT REVIEWING IP ADDR SCHEMES
# ==============================================================================

# 1. System Identity & Time Setup
/system identity set name="RTR-KITALE-001"
/system clock set time-zone-name="Africa/Nairobi"
/system ntp client set enabled=yes
/system ntp client servers add address="0.africa.pool.ntp.org"
/system ntp client servers add address="1.africa.pool.ntp.org"

# 2. Bridge & Interface Setup
/interface bridge add name=bridge-hotspot comment="AIMTECH Hotspot Bridge"
/interface bridge port add bridge=bridge-hotspot interface=ether2
/interface bridge port add bridge=bridge-hotspot interface=ether3
/interface bridge port add bridge=bridge-hotspot interface=ether4
/interface bridge port add bridge=bridge-hotspot interface=wlan1

# 3. IP Address & Pool Setup
/ip address add address=192.168.88.1/24 interface=bridge-hotspot comment="Hotspot Gateway"
/ip pool add name=hs-pool-1 ranges=192.168.88.10-192.168.88.254

# 4. DHCP Server Setup
/ip dhcp-server add name=dhcp-hotspot interface=bridge-hotspot lease-time=1h address-pool=hs-pool-1 disabled=no
/ip dhcp-server network add address=192.168.88.0/24 gateway=192.168.88.1 dns-server=192.168.88.1,8.8.8.8

# 5. WAN Configuration (ether1)
/ip dhcp-client add interface=ether1 disabled=no comment="Upstream ISP WAN"

# 6. Firewall & NAT Setup
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="WAN Masquerade"

# 7. Hotspot Server Configuration
/ip hotspot profile add name=aimtech-hs-profile hotspot-address=192.168.88.1 dns-name="hotspot.aimtech.co" html-directory=hotspot login-by=http-chap,http-pap,mac-cookie
/ip hotspot add name=hs-aimtech interface=bridge-hotspot address-pool=hs-pool-1 profile=aimtech-hs-profile disabled=no

# 8. User Group & Restricted API Admin
/user group add name=aimtech-api-group policy=api,rest-ssl,read,write,reboot,test
/user add name=aimtech_admin group=aimtech-api-group password="CHANGE_ME_IN_PRODUCTION_SECURE_PASSWORD" comment="AIMTECH Cloud API Admin"

# 9. Services Security & REST API Configuration
/ip service set winbox disabled=no port=8291
/ip service set ssh disabled=no port=22
/ip service set www disabled=yes
/ip service set api disabled=yes port=8728
/ip service set api-ssl disabled=yes port=8729
/ip service set rest disabled=no port=443 tls-version=only-1.2

# 10. WireGuard Management Tunnel (Optional Remote Management)
/interface wireguard add name=wg-aimtech listen-port=51820 comment="AIMTECH Backend Tunnel"
/ip address add address=10.66.0.2/24 interface=wg-aimtech comment="WireGuard IP"

# Finish Log Notification
:log info "AIMTECH hAP lite setup script completed successfully."
