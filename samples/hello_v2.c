#include <stdio.h>
#include <string.h>

static int checksum(const char *text) {
    int total = 0;
    for (size_t i = 0; i < strlen(text); i++) total += (unsigned char)text[i];
    return total;
}

int main(void) {
    const char *message = "Ultron RE sample v2 with checksum";
    printf("%s -> %d\n", message, checksum(message));
    return 0;
}
