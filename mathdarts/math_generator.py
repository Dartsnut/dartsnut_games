"""Math problem generator for MathDarts game."""

import random


def calculate(a, b, operation):
    """Calculate the result of a operation b.

    Args:
        a: First operand
        b: Second operand
        operation: Operation symbol (+, -, x, ÷)

    Returns:
        float or int: Result of the calculation
    """
    if operation == "+":
        return a + b
    elif operation == "-":
        return a - b
    elif operation == "x":
        return a * b
    elif operation == "÷":
        if b == 0:
            return float("inf")  # Avoid division by zero
        return a / b
    else:
        raise ValueError(f"Unknown operation: {operation}")


def generate_wrong_answer(a, b, operation, correct_answer):
    """Generate a wrong answer using common calculation mistakes.

    Args:
        a: First operand
        b: Second operand
        operation: Operation symbol
        correct_answer: The correct answer

    Returns:
        int or float: A wrong answer based on common mistakes
    """
    # Include some operation-specific error patterns, especially for +, -, and x
    mistake_type = random.choice(
        [
            "wrong_operation",
            "off_by_one",
            "order_mistake",
            "simple_error",
            "place_value",
            "carry_borrow",
            "times_table",
        ]
    )

    if mistake_type == "wrong_operation":
        # Use a different operation
        wrong_ops = [op for op in ["+", "-", "x", "÷"] if op != operation]
        wrong_op = random.choice(wrong_ops)
        wrong = calculate(a, b, wrong_op)
        # Ensure it's different from correct answer
        if wrong == correct_answer:
            wrong = correct_answer + random.randint(1, 10)

    elif mistake_type == "off_by_one":
        # Off by 1-5 around the correct answer
        offset = random.randint(1, 5)
        if random.choice([True, False]):
            wrong = correct_answer + offset
        else:
            # Don't go negative; for division, also avoid 0
            if operation == "÷":
                wrong = max(1, correct_answer - offset)
            else:
                wrong = max(0, correct_answer - offset)

    elif mistake_type == "order_mistake":
        # For subtraction/division, swap operands (with special handling for division)
        if operation == "-":
            wrong = b - a
        elif operation == "÷":
            # Swapping operands for division usually gives a fraction < 1,
            # which ends up as 0 after integer conversion. Instead, make
            # a small relative error around the correct answer but keep it >= 1.
            delta = random.randint(1, 5)
            if random.choice([True, False]):
                wrong = correct_answer + delta
            else:
                wrong = correct_answer - delta
                if wrong < 1:
                    wrong = correct_answer + delta
        else:
            # For + and x, order doesn't matter, so use off-by-one
            wrong = correct_answer + random.randint(1, 5)

    elif mistake_type == "times_table" and operation == "x":
        # Common multiplication fact mistakes: using a nearby factor
        if isinstance(correct_answer, (int, float)):
            ca = int(correct_answer)
        else:
            ca = correct_answer

        candidates = []

        # Use (a ± 1) * b if positive
        for da in (-1, 1):
            if a + da > 0:
                candidates.append((a + da) * b)

        # Use a * (b ± 1) if positive
        for db in (-1, 1):
            if b + db > 0:
                candidates.append(a * (b + db))

        # Filter out the correct answer and non-positive values
        candidates = [c for c in candidates if c != ca and c > 0]

        if candidates:
            wrong = random.choice(candidates)
        else:
            # Fallback to a small error around the correct answer
            wrong = ca + random.randint(1, 10)

    elif mistake_type == "carry_borrow":
        # Simulate common carrying/borrowing mistakes for + and -
        if isinstance(correct_answer, (int, float)):
            ca = int(correct_answer)
        else:
            ca = correct_answer

        if operation == "+":
            # Often off by a multiple of 10 when carrying is missed
            step = random.randint(1, 3)  # 10, 20 or 30
            delta = 10 * step
            if random.choice([True, False]):
                wrong = ca + delta
            else:
                wrong = max(0, ca - delta)
        elif operation == "-":
            # Borrowing mistakes often make the result too big/small by tens
            step = random.randint(1, 3)
            delta = 10 * step
            if random.choice([True, False]):
                wrong = max(0, ca - delta)
            else:
                wrong = ca + delta
        else:
            # Fallback for other operations
            wrong = ca + random.randint(1, 5)

    elif mistake_type == "place_value":
        # Misreading or miswriting digits (e.g., 42 -> 24)
        if isinstance(correct_answer, int) and abs(correct_answer) >= 10:
            sign = -1 if correct_answer < 0 else 1
            s = str(abs(correct_answer))
            if len(s) >= 2:
                # Swap the last two digits
                s_swapped = s[:-2] + s[-1] + s[-2]
                wrong = sign * int(s_swapped)
            else:
                wrong = correct_answer + random.randint(1, 5)
        else:
            wrong = correct_answer + random.randint(1, 5)

    else:  # simple_error
        # Simple arithmetic error: add/subtract a small amount
        error = random.randint(1, 10)
        if random.choice([True, False]):
            wrong = correct_answer + error
        else:
            # Don't go negative; for division, also avoid 0
            if operation == "÷":
                wrong = max(1, correct_answer - error)
            else:
                wrong = max(0, correct_answer - error)

    # Ensure wrong answer is different from correct answer
    if wrong == correct_answer:
        wrong = correct_answer + 1

    # For integer operations, ensure wrong answer is also integer
    if isinstance(correct_answer, int) and isinstance(wrong, float):
        wrong = int(wrong)

    # For division questions, avoid 0 as a wrong answer since results are >= 1
    if operation == "÷" and isinstance(correct_answer, (int, float)) and correct_answer >= 1:
        if wrong <= 0:
            wrong = max(1, int(correct_answer) + random.randint(1, 5))

    # For multiplication questions, avoid trivial wrong answers like 0 or 1
    # when the correct answer is reasonably large.
    if operation == "x" and isinstance(correct_answer, (int, float)):
        ca_int = int(correct_answer)
        if ca_int >= 4 and wrong <= 1:
            # Nudge the wrong answer near the correct one instead
            delta = random.randint(2, 5)
            if random.choice([True, False]):
                wrong = ca_int + delta
            else:
                wrong = max(2, ca_int - delta)

    return wrong


def generate_question(digits, operations):
    """Generate a math question with correct and wrong answers.

    Args:
        digits: Number of digits for operands (1-3)
        operations: List of available operations

    Returns:
        tuple: (a, b, operation, correct_answer, wrong_answer, correct_is_left)
            where correct_is_left is True if correct answer should be on left
    """
    # Pick random operation
    operation = random.choice(operations)

    # Generate operands with specified digits
    min_val = 10 ** (digits - 1)
    max_val = 10**digits - 1

    # Default operand generation
    a = random.randint(min_val, max_val)
    b = random.randint(min_val, max_val)

    # For single-digit multiplication, avoid trivial 1×something facts:
    # when digits == 1 (min_val == 1), restrict operands to 2–9.
    if operation == "x" and min_val == 1:
        a = random.randint(2, max_val)
        b = random.randint(2, max_val)

    # For division, ensure:
    # - divisor (b) is single-digit (2-9)
    # - dividend (a) stays within the configured digit range
    # - result is an integer
    if operation == "÷":
        # Choose a single-digit divisor between 2 and 9
        b = random.randint(2, 9)

        # Find all possible integer results k such that:
        # a = b * k stays within [min_val, max_val]
        min_k = (min_val + b - 1) // b  # ceil(min_val / b)
        max_k = max_val // b            # floor(max_val / b)

        # There should always be at least one valid k for typical digit ranges,
        # but guard against edge cases just in case.
        if min_k <= max_k:
            k = random.randint(min_k, max_k)
            a = b * k
        else:
            # Fallback: keep original a within range and clamp b to 2-9 factor of a if possible
            possible_divisors = [d for d in range(2, 10) if a % d == 0]
            if possible_divisors:
                b = random.choice(possible_divisors)
            else:
                # Last resort: simple division with single-digit divisor
                b = random.randint(2, 9)

    # Calculate correct answer
    correct_answer = calculate(a, b, operation)

    # Ensure integer result for display
    if isinstance(correct_answer, float) and correct_answer.is_integer():
        correct_answer = int(correct_answer)

    # Generate wrong answer
    wrong_answer = generate_wrong_answer(a, b, operation, correct_answer)

    # Ensure integer wrong answer if correct is integer
    if isinstance(correct_answer, int) and isinstance(wrong_answer, float):
        wrong_answer = int(wrong_answer)

    # Randomly assign left/right
    correct_is_left = random.choice([True, False])

    return (a, b, operation, correct_answer, wrong_answer, correct_is_left)
