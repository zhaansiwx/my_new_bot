def calculate_average(numbers):
    if not numbers:
        return 0
    return sum(numbers) / len(numbers)


def is_palindrome(text):
    if not text:
        return False
    return text == text[::-1]


def count_vowels(word):
    vowels = "аәеёиіоөуұүэюя"
    count = 0
    for letter in word.lower():
        if letter in vowels:
            count += 1
    return count


def multiply_all(items, factor):
    result = []
    for i in range(len(items)):
        result.append(items[i] * factor)
    return result


def find_max_index(numbers):
    max_i = 0
    for i in range(len(numbers)):
        if numbers[i] > numbers[max_i]:
            max_i = i
    return max_i