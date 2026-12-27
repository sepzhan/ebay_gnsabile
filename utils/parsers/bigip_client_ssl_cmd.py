import re


def extract_ltm_str_list(data):
    ltm_str_list = []
    current_str = None

    lines = data.strip().split('\n')
    for line in lines:
        if line.startswith('ltm'):
            if current_str:
                ltm_str_list.append(current_str)
            current_str = line + '\n'
        else:
            current_str += line + '\n'

    if current_str:
        ltm_str_list.append(current_str)

    return ltm_str_list


def parse_infos_for_activation_cert(data, grep_cert, new_cert_name, new_key_name):
    infos_for_activation_cert_list = []
    ltm_str_list = extract_ltm_str_list(data)
    for ltm_str in ltm_str_list:
        infos_for_activation_cert = {}
        if grep_cert in ltm_str:
            patterns = {
                "ssl_profile": r"client-ssl\s(.*?)\s\{",
                "cert_key_chain": r"cert-key-chain {\s+(.*?) {",
            }
            for key, pattern in patterns.items():
                match = re.search(pattern, ltm_str)
                if match:
                    infos_for_activation_cert[key] = match.group(1)
                    infos_for_activation_cert["new_cert_name"] = new_cert_name
                    infos_for_activation_cert["new_key_name"] = new_key_name
            infos_for_activation_cert_list.append(infos_for_activation_cert)

    return infos_for_activation_cert_list


def format_key_name(key_name):
    if key_name.endswith(".crt"):
        return key_name.replace(".crt", ".key")
    elif key_name.endswith(".key"):
        return key_name
    return f"{key_name}.key"
