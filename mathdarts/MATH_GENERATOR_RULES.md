# Math Generator Rules Documentation

## Overview

This document describes the current math problem generation rules implemented in `math_generator.py`. The generator creates math questions with two answer options (one correct, one incorrect) for the MathDarts game.

## Function Reference

The main entry point is `generate_question(digits, operations)` which returns:
- `a`: First operand
- `b`: Second operand  
- `operation`: Operation symbol (+, -, x, ÷)
- `correct_answer`: The correct result
- `wrong_answer`: A plausible incorrect answer
- `correct_is_left`: Boolean indicating if correct answer should be displayed on the left

---

## Rule 1: Operand Generation

### Current Implementation

```110:115:mathdarts/math_generator.py
    # Generate operands with specified digits
    min_val = 10 ** (digits - 1)
    max_val = 10**digits - 1

    a = random.randint(min_val, max_val)
    b = random.randint(min_val, max_val)
```

### Rules

- **Range calculation**: Based on `digits` parameter (1-3)
  - `min_val = 10^(digits - 1)`
  - `max_val = 10^digits - 1`
- **Both operands**: Generated independently using the same range
- **Distribution**: Uniform random distribution within the range

### Examples

| Digits | Min | Max | Example Operands |
|--------|-----|-----|------------------|
| 1      | 1   | 9   | a=5, b=3         |
| 2      | 10  | 99  | a=42, b=17       |
| 3      | 100 | 999 | a=567, b=234     |

### Characteristics

- Operands are independent (no relationship constraints)
- No consideration for difficulty or educational progression
- Equal probability for all values in range

---

## Rule 2: Operation Selection

### Current Implementation

```107:108:mathdarts/math_generator.py
    # Pick random operation
    operation = random.choice(operations)
```

### Rules

- **Selection method**: Uniform random selection from `operations` list
- **Available operations**: `["+", "-", "x", "÷"]` (as defined in `settings.py`)
- **No weighting**: All operations have equal probability
- **No difficulty consideration**: Operations are not weighted by complexity

### Examples

If `operations = ["+", "-", "x"]`:
- Each operation has 33.3% chance of being selected
- Division is excluded in this example

### Characteristics

- Simple uniform distribution
- No adaptive difficulty
- No operation-specific constraints

---

## Rule 3: Division Special Handling

### Current Implementation

```117:146:mathdarts/math_generator.py
    # For division, ensure:
    # - divisor (b) is single-digit (1-9)
    # - dividend (a) stays within the configured digit range
    # - result is an integer
    if operation == "÷":
        # Choose a single-digit divisor between 1 and 9
        b = random.randint(1, 9)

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
            # Fallback: keep original a within range and clamp b to 1-9 factor of a if possible
            possible_divisors = [d for d in range(1, 10) if a % d == 0]
            if possible_divisors:
                b = random.choice(possible_divisors)
            else:
                # Last resort: simple division with single-digit divisor
                b = random.randint(1, 9)
```

### Rules

1. **Single-digit divisor**: `b` is always chosen from 1–9.
2. **Digit range respected for dividend**: `a` is constructed as `a = b * k` with `a` constrained to `[min_val, max_val]`.
3. **Integer results**: The division result `a ÷ b` is always an integer.
4. **Fallback safety**: If no valid `k` exists (edge case), tries to pick a 1–9 divisor of `a`, otherwise still uses a 1–9 divisor.

### Examples

**Example 1: 2-digit mode**
- `digits = 2`, `min_val = 10`, `max_val = 99`
- `b = 7` (single-digit divisor)
- `min_k = ceil(10 / 7) = 2`, `max_k = floor(99 / 7) = 14`
- Pick `k = 8` → `a = 7 * 8 = 56`
- Result: `56 ÷ 7 = 8` ✓

**Example 2: 1-digit mode**
- `digits = 1`, `min_val = 1`, `max_val = 9`
- `b = 3`
- `min_k = ceil(1 / 3) = 1`, `max_k = floor(9 / 3) = 3`
- Pick `k = 2` → `a = 3 * 2 = 6`
- Result: `6 ÷ 3 = 2` ✓

**Example 3: 3-digit mode**
- `digits = 3`, `min_val = 100`, `max_val = 999`
- `b = 9`
- `min_k = ceil(100 / 9) = 12`, `max_k = floor(999 / 9) = 111`
- Pick `k = 45` → `a = 9 * 45 = 405`
- Result: `405 ÷ 9 = 45` ✓

### Notes

- The previous range-violation and O(n) factor search are removed.
- Performance is improved by working directly in result space (`k`) instead of scanning factors of `a`.

---

## Rule 4: Wrong Answer Generation

### Current Implementation

The `generate_wrong_answer()` function uses one of four mistake types, randomly selected:

```43:45:mathdarts/math_generator.py
    mistake_type = random.choice(
        ["wrong_operation", "off_by_one", "order_mistake", "simple_error"]
    )
```

### Mistake Type 1: Wrong Operation

```47:54:mathdarts/math_generator.py
    if mistake_type == "wrong_operation":
        # Use a different operation
        wrong_ops = [op for op in ["+", "-", "x", "÷"] if op != operation]
        wrong_op = random.choice(wrong_ops)
        wrong = calculate(a, b, wrong_op)
        # Ensure it's different from correct answer
        if wrong == correct_answer:
            wrong = correct_answer + random.randint(1, 10)
```

**Rules:**
- Selects a random operation different from the correct one
- Calculates result using wrong operation
- If result accidentally matches correct answer, adds 1-10

**Example:**
- Question: `7 + 5 = ?`
- Wrong operation: `7 - 5 = 2`
- If correct answer was also 2, adds random 1-10 → wrong answer = 2 + 7 = 9

### Mistake Type 2: Off By One

```56:62:mathdarts/math_generator.py
    elif mistake_type == "off_by_one":
        # Off by 1-5
        offset = random.randint(1, 5)
        if random.choice([True, False]):
            wrong = correct_answer + offset
        else:
            wrong = max(0, correct_answer - offset)  # Don't go negative
```

**Rules:**
- Adds or subtracts 1-5 from correct answer
- Prevents negative results (uses `max(0, ...)`)

**Example:**
- Correct: `12`
- Offset: `3`
- Wrong: `12 + 3 = 15` or `12 - 3 = 9`

### Mistake Type 3: Order Mistake

```64:75:mathdarts/math_generator.py
    elif mistake_type == "order_mistake":
        # For subtraction/division, swap operands
        if operation == "-":
            wrong = b - a
        elif operation == "÷":
            if a != 0:
                wrong = b / a
            else:
                wrong = correct_answer + random.randint(1, 10)
        else:
            # For + and x, order doesn't matter, so use off-by-one
            wrong = correct_answer + random.randint(1, 5)
```

**Rules:**
- For subtraction: Calculates `b - a` instead of `a - b`
- For division: Calculates `b / a` instead of `a / b` (if `a ≠ 0`)
- For addition/multiplication: Uses off-by-one (1-5) since order doesn't matter

**Example:**
- Question: `15 - 8 = ?`
- Order mistake: `8 - 15 = -7` (but clamped to 0, so becomes 0 or uses fallback)

### Mistake Type 4: Simple Error

```77:83:mathdarts/math_generator.py
    else:  # simple_error
        # Simple arithmetic error: add/subtract a small amount
        error = random.randint(1, 10)
        if random.choice([True, False]):
            wrong = correct_answer + error
        else:
            wrong = max(0, correct_answer - error)
```

**Rules:**
- Adds or subtracts 1-10 from correct answer
- Prevents negative results

**Example:**
- Correct: `25`
- Error: `7`
- Wrong: `25 + 7 = 32` or `25 - 7 = 18`

### Final Wrong Answer Validation

```85:93:mathdarts/math_generator.py
    # Ensure wrong answer is different from correct answer
    if wrong == correct_answer:
        wrong = correct_answer + 1

    # For integer operations, ensure wrong answer is also integer
    if isinstance(correct_answer, int) and isinstance(wrong, float):
        wrong = int(wrong)

    return wrong
```

**Rules:**
- Guarantees wrong answer ≠ correct answer
- Ensures type consistency (int vs float)

### Characteristics

- **Equal probability**: Each mistake type has 25% chance
- **No difficulty consideration**: All mistake types equally likely regardless of operation
- **Potential issues**:
  - Order mistakes for subtraction can produce negative numbers (clamped to 0)
  - Wrong operation might produce very different magnitudes (e.g., multiplication vs addition)

---

## Rule 5: Answer Formatting

### Current Implementation

```131:143:mathdarts/math_generator.py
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
```

### Rules

1. **Correct answer formatting**:
   - Converts float to int if it's a whole number (e.g., `12.0` → `12`)
   - Preserves float for non-integer results

2. **Wrong answer type matching**:
   - If correct answer is int, wrong answer must also be int
   - Converts float wrong answers to int when needed

### Examples

- `15.0` → `15` (correct answer)
- `15.5` → `15.5` (correct answer, division result)
- Wrong answer `18.0` → `18` (if correct is int)

---

## Rule 6: Answer Positioning

### Current Implementation

```145:146:mathdarts/math_generator.py
    # Randomly assign left/right
    correct_is_left = random.choice([True, False])
```

### Rules

- **Random assignment**: 50% chance correct answer is on left, 50% on right
- **No bias**: Equal probability for both positions

### Characteristics

- Simple random distribution
- No consideration for player patterns or difficulty

---

## Known Issues and Limitations

### 1. Division Range Violation
- **Issue**: Fallback method can produce `a` values exceeding the digit range
- **Example**: 2-digit mode can produce `a = 611` (3 digits)
- **Impact**: Violates user's digit setting expectation

### 2. Inefficient Factor Finding
- **Issue**: Division factor finding is O(n) where n = `a`
- **Impact**: Slow for large numbers (e.g., 3-digit mode with `a = 999`)
- **Current**: Iterates through all numbers 1 to `a`

### 3. Limited Wrong Answer Variety
- **Issue**: Wrong answers may be too similar or too different from correct answer
- **Examples**:
  - Off-by-one (1-5) might be too easy to spot
  - Wrong operation (multiplication vs addition) might be too obviously wrong
- **Impact**: Inconsistent difficulty

### 4. Negative Number Handling
- **Issue**: Order mistakes for subtraction can produce negatives, clamped to 0
- **Example**: `5 - 12` → `-7` → `0` (not a realistic mistake)
- **Impact**: Wrong answer might be obviously wrong (0 is rarely correct)

### 5. No Difficulty Progression
- **Issue**: All questions at same difficulty level for given digit count
- **Impact**: No adaptive learning or skill building

### 6. Operation Distribution
- **Issue**: All operations equally likely regardless of difficulty
- **Impact**: Multiplication/division might be too frequent for beginners

### 7. Wrong Answer Collision
- **Issue**: Multiple validation steps needed to ensure wrong ≠ correct
- **Impact**: Suggests the generation method might need refinement

---

## Areas for Improvement

### Potential Enhancements

1. **Division Generation**
   - Generate `a` and `b` such that `a` is a multiple of `b` from the start
   - Use more efficient factorization (only check up to √a)
   - Ensure `a` stays within digit range in all cases

2. **Wrong Answer Quality**
   - Weight mistake types by operation (e.g., order mistakes more common for subtraction)
   - Ensure wrong answers are within reasonable range of correct answer
   - Add more sophisticated mistake patterns (carrying errors, place value mistakes)

3. **Difficulty Scaling**
   - Progressive difficulty within digit ranges
   - Operation-specific difficulty weights
   - Adaptive difficulty based on player performance

4. **Operand Relationships**
   - For subtraction: Ensure `a ≥ b` to avoid negatives (or allow negatives as feature)
   - For division: Pre-generate compatible pairs
   - For multiplication: Consider limiting to "easier" combinations

5. **Answer Distribution**
   - Ensure wrong answers are plausibly close to correct (e.g., within 20-30%)
   - Avoid obviously wrong answers (like 0 for non-zero operations)

6. **Performance Optimization**
   - Cache common factor lists
   - Pre-generate valid operand pairs for division
   - Optimize factor finding algorithm

---

## Code Structure

```
math_generator.py
├── calculate(a, b, operation)
│   └── Performs basic arithmetic operations
├── generate_wrong_answer(a, b, operation, correct_answer)
│   └── Generates plausible incorrect answer using mistake patterns
└── generate_question(digits, operations)
    └── Main entry point that orchestrates question generation
```

---

## Usage Context

The generator is called from `question_state.py`:

```84:88:mathdarts/states/question_state.py
        if self.question_data is None and state_manager:
            settings = state_manager.get_settings()
            digits = settings.get_digits()
            operations = settings.get_operations()
            self.question_data = generate_question(digits, operations)
```

Settings are managed in `settings.py` with defaults:
- `digits = 2` (1-3 range)
- `selected_operations = ["+", "-", "x", "÷"]` (all operations)

