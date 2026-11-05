"""Fix CRITICAL bug in RoboticsControl.tsx where useEffect blocks were placed AFTER return statement (dead code)."""
import re

path = 'frontend/src/pages/RoboticsControl.tsx'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Step 1: locate the broken block
bug_start_marker = '\n  );\n\n  // ─── IK + Grasp effects'
bug_start = text.find(bug_start_marker)
print(f'bug_start pos: {bug_start}')
if bug_start < 0:
    print('marker not found')
    raise SystemExit(1)

# Find function-ending brace at very end of file
bug_end = text.rfind('\n}\n')
slice_text = text[bug_start:bug_end]
print(f'bug block length: {len(slice_text)}, braces inside: {slice_text.count("{") - slice_text.count("}")}')

# Extract block, strip the leading ');\n\n' (the broken return-close)
block = slice_text
block_stripped = re.sub(r'^\s*\);\s*\n', '', block)

# Step 2: locate proper return sentinel BEFORE bug_start
return_str = '\n  return (\n    <div className="space-y-6">'
return_pos = text.find(return_str)
print(f'proper_return pos: {return_pos}')
if return_pos < 0:
    print('return not found')
    raise SystemExit(1)

# Inject the effects block BEFORE the return statement
new_text = text[:return_pos] + '\n\n' + block_stripped.rstrip() + '\n\n' + text[return_pos:]

# Remove the broken bug block from the end of new_text
bug_idx_in_new = new_text.find(bug_start_marker)
print(f'bug_idx_in_new: {bug_idx_in_new}')
tail = new_text[bug_idx_in_new:]
last_brace = tail.rfind('\n}')
kept_tail = tail[last_brace:]  # keep '\n}'
print(f'kept_tail: {kept_tail!r}')
fixed_text = new_text[:bug_idx_in_new] + kept_tail

# Validate brace balance
open_b = fixed_text.count('{')
close_b = fixed_text.count('}')
print(f'open braces: {open_b}, close braces: {close_b}, delta: {open_b-close_b}')

# Validate no dead-code marker remains
if 'declared after component for stability' in fixed_text:
    print('BUG MARKER still present')
    raise SystemExit(1)

ue = fixed_text.count('useEffect')
print(f'useEffect count: {ue}')

# Verify useEffect blocks are positioned BEFORE the return statement
usee_pos = fixed_text.find('useEffect')
return_pos_fixed = fixed_text.find('  return (')
print(f'first useEffect at: {usee_pos}, return at: {return_pos_fixed}, BEFORE ?: {usee_pos < return_pos_fixed}')

with open(path, 'w', encoding='utf-8') as f:
    f.write(fixed_text)
print(f'OK file size now: {len(fixed_text)}')
