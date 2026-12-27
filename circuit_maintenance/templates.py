xe_lan_port_and_hsrp_port_template = """
<template>
<group name="output">
{{ interface | ORPHRASE }} {{ group }} {{ priority }} {{ preempt }} {{ state }} {{ active }} {{ standby }} {{ virtual_ip }}
</group>
</template>
"""

xr_bgp_asn_template = """
<template>
<group name="output">
router bgp {{ bgp_asn }}
</group>
</template>
"""

xr_ebgp_group_and_route_policy_template1 = """
<template>
<group name="output">
router bgp {{ bgp_as }}
 neighbor {{ neighbor_ip }}
  use neighbor-group {{ neighbor_group }}
   route-policy {{ route_policy }} {{ direction }}
</group>
</template>
"""

xr_ebgp_group_and_route_policy_template2 = """
<template>
<group name="output">
router bgp {{ bgp_as }}
 neighbor {{ neighbor_ip }}
   route-policy {{ route_policy_in }} in
   route-policy {{ route_policy_out }} out
</group>
</template>
"""

xr_lan_port_template = """
<template>
<group name="output">
{{ interface }} {{ group }} {{ priority }} {{ preempt }} {{ state }} {{ active }} {{ standby }} {{ group_addr }}
</group>
</template>
"""

xr_hsrp_group_and_hsrp_priority_template = """
<template>
<group name="output">
   hsrp {{ hsrp_group }}
    priority {{ hsrp_priority }}
</group>
</template>
"""

xe_bgp_asn_and_ebgp_group_and_route_policy_template = """
<template>
<group name="output">
router bgp {{ bgp_asn }}
 neighbor {{ neighbor_ip }} route-map {{ route_map_in }} in
 neighbor {{ neighbor_ip }} route-map {{ route_map_out }} out
</group>
</template>
"""

xe_lan_port_and_hsrp_group_and_hsrp_priority_template = """
<template>
<group name="output">
{{ interface | ORPHRASE }} {{ hsrp_group }} {{ hsrp_priority }} {{ preempt }} {{ state }} {{ active }} {{ standby }} {{ virtual_ip }}
</group>
</template>
"""

xe_hsrp_group_and_hsrp_priority_template = """
<template>
<group name="output">
 standby {{ hsrp_group }} priority {{ hsrp_priority }}
</group>
</template>
"""

juniper_ebgp_group_template = """
<template>
<group name="output">
set protocols bgp group {{ ebgp_group }} neighbor {{ neighbor_ip }} description {{ desc }}
</group>
</template>
"""

juniper_lcl_ip_and_vrrp_priority_template = """
<template>
<group name="output">
set interfaces {{ interface | ORPHRASE }} family inet address {{ lcl_ip }} vrrp-group {{ vrrp_group }} priority {{ priority }}
</group>
</template>
"""

juniper_route_map_template = """
<template>
<group name="output">
set protocols bgp group {{ bgp_group }} neighbor {{ neighbor_ip }} import {{ route_map_in }}
set protocols bgp group {{ bgp_group }} neighbor {{ neighbor_ip }} export {{ route_map_out }}
</group>
</template>
"""

sub_interface_template = """
<template>
<group name="output">
{{ interface_name }} up up {{ description }}
</group>
</template>
"""
