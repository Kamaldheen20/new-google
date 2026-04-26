# Read the file
with open('google_workspace.py', 'r') as f:
    lines = f.readlines()

# Find the problematic lines and fix them
fixed = []
for i, line in enumerate(lines):
    # Lines with 12 spaces need to be reduced to 8 spaces (within the authenticate block)
    if line.startswith('            ') and len(line) > 4:
        fixed.append(line[4:])  # Remove 4 spaces
    else:
        fixed.append(line)

with open('google_workspace.py', 'w') as f:
    f.writelines(fixed)

print('Fixed indentation')
