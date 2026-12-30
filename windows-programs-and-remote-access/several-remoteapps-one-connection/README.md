# Several Windows programs as windows of Linux, over one connection

**State: notes and commands, no program. We use this way of working on our own PCs with a Windows 11 virtual machine. Our program is not here because it is tied to that machine.**

FreeRDP can show one Windows program as a window of your desktop (RemoteApp). This is what we learned when we wanted several of them, each under its own icon. For windows out of place with several monitors, and a covered panel, see [freerdp-remoteapp-monitors](../freerdp-remoteapp-monitors/).

## 1. Windows has to allow the program

Windows 11 Pro only opens as RemoteApp the programs on a list in the registry. One key per program, as administrator:

    $k = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Terminal Server\TSAppAllowList\Applications\notepad'
    New-Item $k -Force
    New-ItemProperty $k Name -Value 'notepad' -Force
    New-ItemProperty $k Path -Value 'C:\Windows\System32\notepad.exe' -Force

Keep a copy first: `reg export "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Terminal Server\TSAppAllowList" before.reg`. To undo, delete the key. No restart is needed. Then:

    xfreerdp3 /v:server /u:user /sec:nla "/app:program:||notepad"

Do not set `fDisabledAllowList` to 1, as many guides say. That opens every program of the machine to every account that can connect.

## 2. One connection for all of them

Windows 11 accepts one session at a time. With one connection per icon, the second program throws the first one out.

What works: the first icon makes the connection and starts a small helper script inside Windows. The other icons leave a request in a folder of the PC that the connection shares (`/drive:name,/folder`, seen from Windows as `\\tsclient\name`). The helper starts the program, in the same session.

Things to take care of:

- **The same icon twice.** Bring the open window to the front (`_NET_ACTIVE_WINDOW`) and do not start a second copy.
- **The program is open in another session of the same account.** Ask before you close anything. Say that work not saved is lost.
- **The end.** When the last window closes, end the session (`logoff`), but not while a program is still working without a window.
- On Windows 11, start PowerShell with `conhost.exe --headless`. Otherwise its terminal shows up as one more window.

## 3. The right icon in the bar

FreeRDP gives every window the class `RAIL:<number>`, so GNOME puts them all under one unknown icon. Change `WM_CLASS` of each window to a name of yours, and put the same name in `StartupWMClass` of the `.desktop` file.

If one program still shows the wrong icon, look at `WM_TRANSIENT_FOR`. GNOME gives a window the icon of the window it depends on, and some programs have a hidden 1×1 window as the owner of the big one. Change the hidden one first and the visible one after: GNOME only looks again when the class of the window itself changes.

## 4. Password and identity

- Keep the password in the keyring of the desktop and send it with `/from-stdin:force`. On the command line, every program on the PC can read it.
- `/cert:tofu` keeps the identity of the server the first time and refuses another one later. Windows makes a new certificate every six months, so once in a while the refusal is only that. Compare the fingerprint inside Windows before you accept it.
- Do not test the password with `+auth-only`: it left half a session behind, and the next connection waited a whole minute.

## 5. Two that cost us time

- If somebody else is connected, Windows asks who stays. With RemoteApp windows, the mouse does not reach that question. Look for `LOGON_MSG_BUMP_OPTIONS` in the output of FreeRDP and ask it yourself.
- A question from Windows for administrator rights (UAC) holds all the other programs until it is answered.

## The whole desktop of Windows, with your printer and your files

Remmina is enough. In the settings of the connection turn on "Share printers" and choose a shared folder.

## Tested

With FreeRDP 3.33.1 on Ubuntu 26.04 and Windows 11: the shared connection, the requests, the questions and the classes, on a test machine and in daily use.

## Not tested

- The PowerShell lines above in this short form.
- Windows Server, where several sessions at a time are normal.
- That GNOME then shows the right icon in the case of the hidden window: we read it in its code.
