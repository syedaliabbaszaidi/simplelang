// Test 3: Missing closing brace
// ERROR: The if-block opening brace is never closed.

int x;
x = 5;
if (x > 0) {
    x = x - 1;
    // Missing '}' to close the if block
