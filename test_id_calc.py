# Test the ID calculation
test_values = [3.1, 4.1, 115.0, 115.1, 116.0, 118.0, 118.1]

print("Old method (int(float(x)) * 100):")
for val in test_values:
    print(f"  OP_NO={val} -> ID={int(float(val)) * 100}")

print("\nNew method (int(float(x) * 100)):")
for val in test_values:
    print(f"  OP_NO={val} -> ID={int(float(val) * 100)}")
