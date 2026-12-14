' Runs the bridge with python.exe and no window (python.exe, not pythonw.exe, so an existing firewall rule applies).
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = root
sh.Run "python.exe """ & root & "\bridge\server.py""", 0, False
