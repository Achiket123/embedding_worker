import os
def load_env(file_path:str='.env'):
    if not os.path.exists(file_path):
        return

    lines = open(file_path).readlines()
    for line in lines:
        if line.startswith("#") or not line.strip():
            continue

        key, value = line.strip().split('=', 1)
        os.environ[key] = value
