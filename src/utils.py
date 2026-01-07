def info(msg: str) -> None:
    print(f"\033[92mINFO:\033[0m {msg}")

def warn(msg: str) -> None:
    print(f"\033[93mWARN:\033[0m {msg}")

def error(msg: str) -> None:
    print(f"\033[91mERROR:\033[0m {msg}")
