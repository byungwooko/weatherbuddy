#!/usr/bin/env python3

import os
import sys

print("=== Weather Test Only ===")

try:
    import morning
    print("✓ morning module imported successfully")
    
    # Test message composition
    message = morning.compose_message()
    print(f"✓ Message composed successfully!")
    print(f"Message length: {len(message)} characters")
    print("\n=== Message Preview ===")
    print(message[:500] + "..." if len(message) > 500 else message)
    print("=== End Preview ===")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n=== Test Complete ===")
