from typing import TypedDict

BigipSysLicense = TypedDict('BigipSysLicense', {
    "registration_key": str,
    "licensed_on": str,
    "check_date": str,
    "platform_id": str,
    "serial_number": str
})
