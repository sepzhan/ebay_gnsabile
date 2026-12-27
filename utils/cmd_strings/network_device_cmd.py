SHOW_VLAN_BRIEF = "show vlan brief"
SHOW_INTERFACE_DESCRIPTION = "show interface description"
SHOW_INTERFACE_STATUS = "show interface status"
JUNIPER_SHOW_INTERFACES_DESCRIPTIONS = "show interfaces descriptions"
JUNIPER_SHOW_INTERFACES_TERSE = "show interfaces terse"
SHOW_INTERFACE_TRUNK_AND_VOICE_VLAN = "show interfaces switchport | include Name|Voice VLAN|Administrative Mode"
SHOW_INTERFACE_TRUNK_ARISTA = "show interfaces switchport | include Name|Operational Mode"
SHOW_INTERFACE_TRUNK_NEXUS = "show interface switchport | include 'Name|Operational Mode'"
SHOW_RUN_SPANNING_TREE = "show running-config interface {0} | include spanning-tree"

MINI_HUB_OSPF_COST = "show ospf interface {0} | include Cost"
SPOKEN_OSPF_COST = "show ip ospf interface {0} | include Cost"
CISCO_ROUTER_LOCAL_IP = "show ip interface {0} | include Internet"
CISCO_IOS_XR_LOCAL_IP = "show ipv4 interface {0} | include Internet"
JUNIPER_ROUTER_LOCAL_IP = "show interface {0} terse"

JUNIPER_ROUTER_EBGP_GROUP = "show configuration | display set | match {0}"
JUNIPER_ROUTER_BR_LAN_PORT = "show vrrp brief"
JUNIPER_ROUTER_BR_LCL_IP_AND_VRRP_PRIORITY = "show configuration | display set | match {0} | match priority"
JUNIPER_ROUTER_BR_ROUTE_MAP_OUT_AND_IN = "show configuration | display set | match {0}"


CISCO_IOS_XR_BGP_ASN = "show running-config | include router bgp"
CISCO_IOS_XR_EBGP_GROUP_AND_ROUTE_POLICY = "show running-config router bgp {0} neighbor {1}"
CISCO_IOS_XR_BR_LAN_PORT = "show hsrp ipv4 brief"
CISCO_IOS_XR_BR_HSRP_GROUP_AND_HSRP_PRIORITY = "show running-config router hsrp"


CISCO_ROUTER_EBGP_GROUP_AND_BGP_ASN_AND_ROUTE_POLICY = "show running-config | section router bgp"
CISCO_ROUTER_BR_LAN_PORT = "show standby brief"
CISCO_ROUTER_BR_HSRP_GROUP_AND_HSRP_PRIORITY = "show running-config interface {0}"

TYC1_BR01_AND_YYZ3_BR01_HSRP_PORT = "show standby brief"

CISCO_IOS_XR_SUB_INTERFACE = "show interfaces description | include {0}. | exclude :{1}. | exclude admin-down"
JUNIPER_ROUTER_SUB_INTERFACE = "show interfaces descriptions | match {0}. | except :{1}."
JUNIPER_ROUTER_SUB_INTERFACE_SPECIAL = "show interfaces descriptions | match {0}."
