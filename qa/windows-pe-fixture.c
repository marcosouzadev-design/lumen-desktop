/* Original harmless PE fixture. No files, network or child processes. */
#include <windows.h>
void entry(void) {
    static const char marker[] = "LUMEN_QA_WINDOWS_PE_EXECUTED\r\n";
    DWORD written = 0;
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    BOOL ok = WriteFile(out, marker, sizeof(marker)-1, &written, NULL);
    ExitProcess(ok && written == sizeof(marker)-1 ? 42 : 1);
}
