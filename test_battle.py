import pytest
from battle import (
    calculate_average,
    count_vowels,
    find_max_index,
    is_palindrome,
    multiply_all,
)


def test_calculate_average_normal():
    assert calculate_average([10, 20, 30]) == 20.0


def test_calculate_average_empty():
    # Если пустой список не должен ронять программу с ZeroDivisionError
    assert calculate_average([]) == 0


def test_is_palindrome_empty_string():
    # Граничный случай: пустая строка не должна считаться палиндромом
    assert is_palindrome("") is False


def test_count_vowels():
    assert count_vowels("сәлем") == 2


def test_multiply_all_includes_last_element():
    assert multiply_all([1, 2, 3], 2) == [2, 4, 6]


def test_find_max_index():
    # Максимум 50 находится по индексу 1
    assert find_max_index([10, 50, 20]) == 1