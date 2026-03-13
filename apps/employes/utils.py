import random


# Utility function to generate a random recovery code
def generate_recovery_code(length=6):
    """Generates a random recovery code of specified length."""
    digits = "0123456789"
    return "".join(random.choice(digits) for _ in range(length))
