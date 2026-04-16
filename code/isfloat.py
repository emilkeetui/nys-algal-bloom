# Function to check if a string can be converted to float
def is_float(value):
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False