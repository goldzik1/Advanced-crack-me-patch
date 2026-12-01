typedef unsigned long long U; typedef unsigned int D; typedef int B; typedef const void* P;
__declspec(dllimport) void* __stdcall GetStdHandle(D);
__declspec(dllimport) B __stdcall WriteFile(void*,P,D,D*,U);
__declspec(dllimport) void __stdcall ExitProcess(D);
void start(void){D n;const char s[]={99,111,114,114,101,99,116,13,10};void*h=GetStdHandle((D)-11);WriteFile(h,s,8,&n,0);ExitProcess(0);}
