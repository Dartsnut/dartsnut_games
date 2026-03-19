"""Flag question generator for FlagOfTheWorld game."""

import os
import random


def extract_country_name(filename):
    """Extract country name from flag filename.
    
    Args:
        filename: Flag filename (e.g., "adandorra.png", "aeunitedarabemirates.png")
        
    Returns:
        str: Country name (e.g., "andorra", "unitedarabemirates")
    """
    # Remove .png extension
    name = filename[:-4] if filename.lower().endswith(".png") else filename
    # Remove 2-letter country code prefix
    if len(name) > 2:
        return name[2:]
    return name


def get_all_flags(assets_dir):
    """Get all flag files from assets directory.
    
    Args:
        assets_dir: Path to assets directory
        
    Returns:
        list: List of (filename, country_name, full_path) tuples
    """
    flags = []
    if not os.path.isdir(assets_dir):
        return flags
    
    for filename in os.listdir(assets_dir):
        if not filename.lower().endswith(".png"):
            continue
        country_name = extract_country_name(filename)
        full_path = os.path.join(assets_dir, filename)
        flags.append((filename, country_name, full_path))
    
    return flags


def generate_question(assets_dir):
    """Generate a flag question with correct and wrong country name options.
    
    Args:
        assets_dir: Path to assets directory containing flag images
        
    Returns:
        tuple: (flag_path, correct_country, wrong_country, correct_is_left)
            where correct_is_left is True if correct answer should be on left
    """
    # Get all available flags
    flags = get_all_flags(assets_dir)
    
    if len(flags) < 2:
        # Need at least 2 flags to generate a question
        raise ValueError("Need at least 2 flag images to generate questions")
    
    # Pick random flag for the question
    flag_filename, correct_country, flag_path = random.choice(flags)
    
    # Pick a different flag for wrong answer
    wrong_flags = [(f, c, p) for f, c, p in flags if c != correct_country]
    if not wrong_flags:
        # Fallback: use any flag if somehow all are the same
        wrong_flags = flags
    
    wrong_filename, wrong_country, _ = random.choice(wrong_flags)
    
    # Randomly assign left/right position
    correct_is_left = random.choice([True, False])
    
    return (flag_path, correct_country, wrong_country, correct_is_left)

