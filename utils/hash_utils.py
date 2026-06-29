import hashlib

def create_hash(*args) -> str:
    """
    Generates a unique SHA-256 hash from the given string arguments.
    :param args:
    :return: hash
    """
    hash_string = "".join(str(args))
    data = str(hash_string)

    return hashlib.sha256(data.encode("utf-8")).hexdigest()




