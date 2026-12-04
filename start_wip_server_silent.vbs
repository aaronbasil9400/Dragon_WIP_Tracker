' ============================================================
'  Dragon WIP Tracker - Silent Server Launcher
'  Starts server.py with NO console/CMD window and opens
'  the dashboard in the default browser.
'  Double-click this file (or the shortcut) to start.
' ============================================================
Option Explicit

Dim fso, shell, baseDir, serverPy, logFile, port, url
Dim pythonExe, launcherCmd, rc, waited

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

baseDir  = fso.GetParentFolderName(WScript.ScriptFullName)
serverPy = fso.BuildPath(baseDir, "server.py")
logFile  = fso.BuildPath(baseDir, "server_console.log")
port     = 8080
url      = "http://localhost:" & port & "/"

If WScript.Arguments.Count > 0 Then
    Select Case WScript.Arguments(0)
        Case "630-036-30", "630-036-32", "630-035-40"
            url = url & "tesla/" & WScript.Arguments(0)
        Case Else
            MsgBox "Unknown Tesla part number: " & WScript.Arguments(0), _
                   vbExclamation, "Dragon WIP Server"
            WScript.Quit 1
    End Select
End If

' ---- Sanity check -------------------------------------------------
If Not fso.FileExists(serverPy) Then
    MsgBox "server.py was not found next to this launcher:" & vbCrLf & serverPy, _
           vbCritical, "Dragon WIP Server"
    WScript.Quit 1
End If

' ---- Already running? Just open the dashboard ----------------------
If IsPortListening(port) Then
    shell.Run url, 1, False
    WScript.Quit 0
End If

' ---- Locate a windowless Python ------------------------------------
launcherCmd = ""

pythonExe = FindExe("pythonw.exe")
If pythonExe <> "" Then
    launcherCmd = """" & pythonExe & """ """ & serverPy & """"
Else
    ' pythonw.exe is normally beside python.exe - derive it
    Dim py, candidate
    py = FindExe("python.exe")
    If py <> "" Then
        candidate = fso.BuildPath(fso.GetParentFolderName(py), "pythonw.exe")
        If fso.FileExists(candidate) Then
            launcherCmd = """" & candidate & """ """ & serverPy & """"
        End If
    End If
End If

If launcherCmd = "" Then
    ' Fall back to the Python launcher (pyw.exe is windowless)
    Dim pyw
    pyw = FindExe("pyw.exe")
    If pyw <> "" Then
        launcherCmd = """" & pyw & """ -3 """ & serverPy & """"
    End If
End If

If launcherCmd = "" Then
    ' Last resort: python.exe started with a hidden window
    py = FindExe("python.exe")
    If py = "" Then
        MsgBox "Python 3 was not found." & vbCrLf & vbCrLf & _
               "Install Python 3 or add it to PATH, then try again.", _
               vbCritical, "Dragon WIP Server"
        WScript.Quit 1
    End If
    launcherCmd = """" & py & """ """ & serverPy & """"
End If

' ---- Start it hidden, capture any crash output to a log ------------
' cmd /c is used only for stdout/stderr redirection; window style 0
' makes it completely invisible. No console window is ever shown.
shell.CurrentDirectory = baseDir
rc = shell.Run("cmd /d /s /c """ & launcherCmd & " >> """ & logFile & """ 2>&1""", 0, False)

If rc <> 0 Then
    MsgBox "The server process could not be started (error " & rc & ").", _
           vbCritical, "Dragon WIP Server"
    WScript.Quit 1
End If

' ---- Wait until the port is listening, then open the dashboard -----
waited = 0
Do While waited < 10000
    WScript.Sleep 300
    waited = waited + 300
    If IsPortListening(port) Then Exit Do
Loop

If Not IsPortListening(port) Then
    MsgBox "The server did not start on port " & port & "." & vbCrLf & _
           "Check " & logFile, vbExclamation, "Dragon WIP Server"
    WScript.Quit 1
End If

shell.Run url, 1, False

' ====================================================================
' Helpers
' ====================================================================
Function FindExe(exeName)
    Dim exec, line, comspec
    FindExe = ""
    comspec = shell.ExpandEnvironmentStrings("%ComSpec%")
    On Error Resume Next
    Set exec = shell.Exec(comspec & " /c where " & exeName)
    If Err.Number = 0 Then
        Do While Not exec.StdOut.AtEndOfStream
            line = Trim(exec.StdOut.ReadLine())
            If line <> "" Then
                FindExe = line
                Exit Function
            End If
        Loop
    End If
    Err.Clear
    On Error GoTo 0
End Function

' Returns True if something is already listening on the port.
' Uses netstat instead of HTTP so it can never hang.
Function IsPortListening(portNum)
    Dim exec, line, comspec, needle
    IsPortListening = False
    needle = ":" & portNum & " "
    comspec = shell.ExpandEnvironmentStrings("%ComSpec%")

    On Error Resume Next
    Set exec = shell.Exec(comspec & " /c netstat -ano -p tcp | findstr /I ""LISTENING""")
    If Err.Number <> 0 Or Not IsObject(exec) Then
        Err.Clear
        On Error GoTo 0
        Exit Function
    End If

    Do While Not exec.StdOut.AtEndOfStream
        line = exec.StdOut.ReadLine()
        If InStr(line, needle) > 0 Then
            IsPortListening = True
        End If
    Loop

    Err.Clear
    On Error GoTo 0
End Function
