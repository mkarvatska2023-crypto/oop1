
def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def multiply(a, b):
    return a * b


def divide(a, b):
    if b == 0:
        raise ValueError("На нуль ділити не можна")
    return a / b


if __name__ == "__main__":
    print("Простий калькулятор")
    print("Додавання:", add(10, 5))
    print("Віднімання:", subtract(10, 5))
    print("Множення:", multiply(10, 5))
    print("Ділення:", divide(10, 5))
