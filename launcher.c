#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

int WINAPI WinMain(HINSTANCE instance,HINSTANCE previous,LPSTR args,int show) {
    wchar_t folder[4096],exe[4200],cmd[8400];
    DWORD n=GetModuleFileNameW(NULL,folder,4096);
    if(!n || n>=4096) return 1;
    wchar_t *slash=wcsrchr(folder,L'\\');
    if(!slash) return 1;
    *slash=0;
    swprintf(exe,4200,L"%ls\\runtime\\pythonw.exe",folder);
    int check=!strcmp(args,"--test-ui");
    const wchar_t *flag=check ? L"--test-ui" : (!strcmp(args,"--autostart") ? L"--autostart" : L"");
    swprintf(cmd,8400,L"\"%ls\" -B -X utf8 \"%ls\\app\\BurmaldaMic.py\" %ls",exe,folder,flag);
    STARTUPINFOW start={0};
    PROCESS_INFORMATION process={0};
    start.cb=sizeof(start);
    if(!CreateProcessW(exe,cmd,NULL,NULL,FALSE,0,NULL,folder,&start,&process)) {
        MessageBoxW(NULL,L"Cannot start BurmaldaMic. Extract the complete ZIP first.",L"BurmaldaMic",MB_ICONERROR);
        return 1;
    }
    CloseHandle(process.hThread);
    DWORD code=0;
    if(check || WaitForSingleObject(process.hProcess,1800)==WAIT_OBJECT_0) {
        WaitForSingleObject(process.hProcess,INFINITE);
        GetExitCodeProcess(process.hProcess,&code);
        if(code && !check)
            MessageBoxW(NULL,L"Run Diagnose.cmd for details.",L"BurmaldaMic",MB_ICONERROR);
    }
    CloseHandle(process.hProcess);
    return (int)code;
}
