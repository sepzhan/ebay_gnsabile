## firewall & LB auto-retrieve

### Ansible data retrieve
#### Firewall - collection paloaltonetworks.panos
1. module - panos_op: show system info
	- playbook args:
		```
		{
		  "provider": {
		    "ip_address": <ip>,
		    "username": <username>,
		    "password": <password>,
		  },
		  "cmd": "show system info"
		}
		```
	- operation result:
		```json
		{
		  "hostname": "manchineel-a",
		  "ip-address": "10.246.101.17",
		  "public-ip-address": "unknown",
		  "netmask": "255.255.255.128",
		  "default-gateway": "10.246.101.1",
		  "is-dhcp": "no",
		  "ipv6-address": "unknown",
		  "ipv6-link-local-address": "fe80::290:bff:fe1e:c466/64",
		  "ipv6-default-gateway": null,
		  "mac-address": "00:90:0b:1e:c4:66",
		  "time": "Thu May 28 00:21:12 2020",
		  "uptime": "133 days, 9:19:50",
		  "devicename": "manchineel-a",
		  "family": "5000",
		  "model": "PA-5050",
		  "serial": "0009C100566",
		  "cloud-mode": "non-cloud",
		  "sw-version": "8.1.12",
		  "global-protect-client-package-version": "5.0.1",
		  "app-version": "8238-5943",
		  "app-release-date": "2020/02/14 10:40:00 PST",
		  "av-version": "0",
		  "av-release-date": null,
		  "threat-version": "8238-5943",
		  "threat-release-date": "2020/02/14 10:40:00 PST",
		  "wf-private-version": "0",
		  "wf-private-release-date": "unknown",
		  "url-db": "paloaltonetworks",
		  "wildfire-version": "0",
		  "wildfire-release-date": null,
		  "url-filtering-version": "20200528.20110",
		  "global-protect-datafile-version": "0",
		  "global-protect-datafile-release-date": "unknown",
		  "global-protect-clientless-vpn-version": "0",
		  "global-protect-clientless-vpn-release-date": null,
		  "logdb-version": "8.1.8",
		  "platform-family": "5000",
		  "vpn-disable-mode": "off",
		  "multi-vsys": "on",
		  "operational-mode": "normal"
		}
		```
2. module - panos_op: request license info
	- playbook args:
		```
		{
		  "provider": {
		    "ip_address": <ip>,
		    "username": <username>,
		    "password": <password>,
		  },
		  "cmd": "request license info"
		}
		```
	- operation result:
		```json
		[
		  {
		    "feature": "WildFire License",
		    "description": "WildFire signature feed, integrated WildFire logs, WildFire API",
		    "serial": "0009C100566",
		    "issued": "March 16, 2018",
		    "expires": "November 17, 2020",
		    "expired": "no",
		    "authcode": null
		  },
		  {
		    "feature": "GlobalProtect Portal",
		    "description": "GlobalProtect Portal License",
		    "serial": "0009C100566",
		    "issued": "March 16, 2018",
		    "expires": "Never",
		    "expired": "no",
		    "authcode": null
		  },
		  {
		    "feature": "Threat Prevention",
		    "description": "Threat Prevention",
		    "serial": "0009C100566",
		    "issued": "March 16, 2018",
		    "expires": "November 17, 2020",
		    "expired": "no",
		    "authcode": null
		  },
		  {
		    "feature": "PAN-DB URL Filtering",
		    "description": "Palo Alto Networks URL Filtering License",
		    "serial": "0009C100566",
		    "issued": "March 16, 2018",
		    "expires": "November 17, 2020",
		    "expired": "no",
		    "authcode": null
		  },
		  {
		    "feature": "GlobalProtect Gateway",
		    "description": "GlobalProtect Gateway License",
		    "serial": "0009C100566",
		    "issued": "March 16, 2018",
		    "expires": "November 17, 2020",
		    "expired": "no",
		    "authcode": null
		  }
		]
		```

#### LoadBalancer - collection f5networks.f5_modules
1. module - bigip_command: show sys license
	- playbook args:
		```
		{
		  "provider": {  
		    "auth_provider": "tmos",  
		    "server": <host>,  
		    "validate_certs": false,  
		    "user": <user>,  
		    "password": <password>  
		  },
		  "commands": "show sys license",
		  "transport": "cli"
		}
		```
 	- operation result:
		```
		Sys::License
		Licensed Version         10.2.4
		Registration key         TGQMW-BHVVU-WBIKF-LZDSF-NWNUNKJ
		Licensed On              2012/09/19
		Service Check Date       2018/08/06
		Platform ID              C106
		Appliance Serial Number  f5-exjt-hzqm
		```
2. module - bigip_device_info
	- playbook args:
		```
		{
		  "provider": {  
		    "auth_provider": "tmos",  
		    "server": <host>,  
		    "validate_certs": false,  
		    "user": <user>,  
		    "password": <password>  
		  },
		  "gather_subset": "devices"
		}
		```
	- operation result:
		```json
		{
		  "full_path": "/Common/lvs-entlb-003.corp.ebay.com", 
		  "name": "lvs-entlb-003.corp.ebay.com", 
		  "active_modules": [
		    "Protected Workspace", 
		    "Remote Desktop", 
		    "Machine Certificate Checks", 
		    "Anti-Virus Checks", 
		    "Max SSL, i4800", 
		    "Rate Shaping", 
		    "APM, Limited", 
		    "APM, Web Application", 
		    "Firewall Checks", 
		    "Network Access", 
		    "Secure Virtual Keyboard", 
		    "App Tunnel", 
		    "Base Endpoint Security Checks", 
		    "Max Compression, i4800"
		  ], 
		  "base_mac_address": "f4:15:63:70:d1:80", 
		  "build": "0.0.5", 
		  "chassis_id": "f5-guuz-geme   ", 
		  "chassis_type": "individual", 
		  "configsync_address": "1.1.1.1", 
		  "edition": "Point Release 4", 
		  "failover_state": "active", 
		  "hostname": "lvs-entlb-003.corp.ebay.com", 
		  "management_address": "10.232.154.102", 
		  "marketing_name": "BIG-IP i4800", 
		  "multicast_address": "any6", 
		  "optional_modules": [
		    "Access Policy Manager, Base, i48XX", 
		    "Access Policy Manager, Max, i48XX", 
		    "Advanced Firewall Manager, i4XXX", 
		    "Advanced Protocols", 
		    "Advanced Web Application Firewall, i4XXX", 
		    "Anti-Bot Mobile, I4XXX", 
		    "App Mode (TMSH Only, No Root/Bash)", 
		    "Application Security Manager, i4XXX", 
		    "ASM to AWF Upgrade, i4XXX", 
		    "BIG-IP, DNS (1K)", 
		    "BIG-IP, DNS and GTM Upgrade (1K TO MAX)", 
		    "BIG-IP, Multicast Routing", 
		    "Carrier Grade NAT, i4XXX", 
		    "DataSafe, i4XXX", 
		    "DNS Services", 
		    "External Interface and Network HSM", 
		    "FIPS 140-2, i4X00/i5X00/i7X00/i10X00/i11X00/i15X00", 
		    "Intrusion Prevention System, i4XXX", 
		    "IP Intelligence, 1Yr, 3900/4XXX/i4XXX", 
		    "IP Intelligence, 3Yr, 3900/4XXX/i4XXX", 
		    "IPS, 1Yr, i2XXX / i4XXX", 
		    "IPS, 3Yr, i2XXX / i4XXX", 
		    "Link Controller", 
		    "LTM to Best Upgrade, i48XX", 
		    "LTM to Better Upgrade, i48XX", 
		    "RAX Module Add-on, i4800", 
		    "Routing Bundle", 
		    "SM2_SM3_SM4, i-Series", 
		    "SSL Orchestrator, 4XXX/i4XXX", 
		    "SSL, Forward Proxy, 4XXX/i4XXX", 
		    "URL Filtering, 1Yr, 4XXX/i4XXX", 
		    "URL Filtering, 3Yr, 4XXX/I4XXX"
		  ], 
		  "platform_id": "C115", 
		  "primary_mirror_address": "1.1.1.1", 
		  "product": "BIG-IP", 
		  "self": "yes", 
		  "software_version": "13.1.3.4", 
		  "timezone": "UTC", 
		  "unicast_addresses": [
		    {
		      "effective_ip": "1.1.1.1", 
		      "effective_port": 1026, 
		      "ip": "1.1.1.1", 
		      "port": 1026
		    }
		  ]
		}
		```
---
## Service API
[https://gns-ansible-dev.corp.ebay.com/gns_ansible/api/v1/swagger/](https://gns-ansible-dev.corp.ebay.com/gns_ansible/api/v1/swagger/)