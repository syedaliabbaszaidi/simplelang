// Test 1: Complete valid SimpleLang program
// Uses ALL constructs: declarations, assignments, expressions,
// if, for, while, function declarations, and function calls.

int farman_add(int a, int b) {
    return a + b;
}

void displayfarmanfunc() {
    int x;
    x = 10;
}

int count;
bool flag;
string name;

count = 0;
flag  = true;

if (count < 10) {
    count = count + 1;
}

for (int i = 0; i < 10; i = i + 1) {
    count = count + i;
}

while (count < 100) {
    count = count + 1;
}

int result;
result = farman_add(5, 3);
displayfarmanfunc();
