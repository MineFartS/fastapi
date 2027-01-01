from datetime import date

def get_version() -> str:
    return date.today().isoformat().replace('-', '.')

