// Test 5: Incorrect function declaration
// ERROR: Missing return type before the function name 'farman_func'.
// All function declarations must begin with a type keyword (int, void, etc.)

farman_func(int a, int b) {     // <-- No return type
    return a + b;
}
