import hashlib
from collections import OrderedDict
from django.contrib.auth.hashers import BasePasswordHasher


class LegacySHA256Hasher(BasePasswordHasher):
    """
    Verifies passwords stored with the OLD system:
    password_hash was just sha256(password).hexdigest()
    New passwords use Django's strong hasher instead.
    """
    algorithm = "legacy_sha256"

    def verify(self, password, encoded):
        try:
            algo, _salt, hash_value = encoded.split("$", 2)
        except ValueError:
            return False
        if algo != self.algorithm:
            return False
        return hashlib.sha256(password.encode()).hexdigest() == hash_value

    def encode(self, password, salt):
        # Never used for new passwords, but required by Django
        return f"{self.algorithm}$legacy${hashlib.sha256(password.encode()).hexdigest()}"

    def safe_summary(self, encoded):
        return OrderedDict([("algorithm", self.algorithm), ("hash", "...")])

    def harden_runtime(self, password, encoded):
        pass