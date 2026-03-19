import argparse
from math_generator import generate_question

OP_SYMBOL_MAP = {
    "+": "+",
    "-": "-",
    "x": "x",
    "*": "x",
    "×": "x",
    "/": "÷",
    "÷": "÷",
}

def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate 100 math questions with correct and wrong answers."
    )
    parser.add_argument(
        "--op",
        type=str,
        required=True,
        help="Target operation (+, -, x, ÷). Also accepts *, ×, / for convenience.",
    )
    parser.add_argument(
        "--digits",
        type=int,
        required=True,
        help="Number of digits for operands (1–3).",
    )
    return parser.parse_args()

def main():
    args = parse_args()

    op_input = args.op.strip()
    if op_input not in OP_SYMBOL_MAP:
        raise ValueError(f"Unsupported operation '{op_input}'. Use one of: {list(OP_SYMBOL_MAP.keys())}")
    operation = OP_SYMBOL_MAP[op_input]

    digits = args.digits
    if not (1 <= digits <= 3):
        raise ValueError("digits must be between 1 and 3.")

    operations = [operation]

    for i in range(1, 101):
        a, b, op, correct, wrong, correct_is_left = generate_question(digits, operations)

        if correct_is_left:
            left, right = correct, wrong
            correct_pos = "left"
        else:
            left, right = wrong, correct
            correct_pos = "right"

        print(f"{i:03d}) {a} {op} {b} = ?")
        print(f"     left:  {left}")
        print(f"     right: {right}")
        print(f"     correct is on: {correct_pos}")
        print("-" * 32)

if __name__ == "__main__":
    main()