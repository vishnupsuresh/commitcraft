import random
from decimal import Decimal, InvalidOperation

def get_valid_amount():
    """Prompts user for a dollar amount and validates it is to the cent."""
    while True:
        user_input = input("Enter the total dollar amount (e.g., 10.50): ").strip()
        try:
            # Use Decimal to avoid floating point precision issues during validation
            amount = Decimal(user_input)
            
            if amount <= 0:
                print("Error: Amount must be greater than zero.")
                continue
            
            # Check if there are more than 2 decimal places
            # We convert to string to check the fractional part
            if amount.as_tuple().exponent < -2:
                print("Error: Amount is not to the cent (too many decimal places).")
                continue
                
            return int(amount * 100)  # Convert to total cents as an integer
        except (InvalidOperation, ValueError):
            print("Error: Invalid dollar format. Please try again.")

def get_valid_people():
    """Prompts user for number of people and validates it is a positive integer."""
    while True:
        user_input = input("Enter the number of people: ").strip()
        if user_input.isdigit():
            num_people = int(user_input)
            if num_people > 0:
                return num_people
            else:
                print("Error: Number of people must be at least 1.")
        else:
            print("Error: Please enter a valid whole number.")

def split_money():
    print("--- Money Splitter Program ---")
    
    # 1. Get and validate inputs
    total_cents = get_valid_amount()
    num_people = get_valid_people()
    
    # 2. Calculate base split
    # We use integer division (//) to truncate the split to the nearest cent
    base_share_cents = total_cents // num_people
    
    # 3. Find the missing amount (the remainder)
    missing_cents = total_cents % num_people
    
    # 4. Create the initial list of shares
    shares = [base_share_cents] * num_people
    
    # 5. Distribute missing cents randomly
    # We create a list of indices (0 to num_people-1) and shuffle them
    # to ensure the extra cents are distributed randomly/fairly.
    if missing_cents > 0:
        indices = list(range(num_people))
        random.shuffle(indices)
        
        # Distribute the cents one by one to the shuffled indices
        for i in range(missing_cents):
            shares[indices[i]] += 1

    # 6. Display Results
    print("\n--- Results ---")
    print(f"Total Amount: ${total_cents/100:,.2f}")
    print(f"People: {num_people}")
    print("-" * 15)
    
    for idx, share in enumerate(shares, 1):
        print(f"Person {idx}: ${share/100:,.2f}")
    
    # Verification check
    total_distributed = sum(shares)
    print("-" * 15)
    print(f"Total Distributed: ${total_distributed/100:,.2f}")
    if total_distributed != total_cents:
        print("Warning: Math error! The amounts do not match.")

if __name__ == "__main__":
    split_money()