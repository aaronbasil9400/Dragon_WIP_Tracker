' ============================================================
'  RAIDEN 640-423-20 OTC WIP - Silent Server Stopper
'  Finds the process listening on port 8080 and stops it.
'  Double-click to stop the dashboard server.
' ============================================================
Option Explicit

Dim shell, fso, comspec, pid, line, exec, parts, i, answer
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
comspec = shell.ExpandEnvironmentStrings("%ComSpec%")
pid = ""

On Error Resume Next
Set exec = shell.Exec(comspec & " /c netstat -ano -p tcp | findstr /I ""LISTENING""")
If Err.Number = 0 Then
    Do While Not exec.StdOut.AtEndOfStream
        line = Trim(exec.StdOut.ReadLine())
        If InStr(line, ":8080 ") > 0 Then
            parts = Split(line, " ")
            ' Walk backwards to the last non-empty token = PID
            For i = UBound(parts) To 0 Step -1
                If Trim(parts(i)) <> "" Then
                    pid = Trim(parts(i))
                    Exit For
                End If
            Next
            If pid <> "" Then Exit Do
        End If
    Loop
End If
Err.Clear
On Error GoTo 0

If pid = "" Then
    MsgBox "The WIP server is not running (nothing is listening on port 8080).", _
           vbInformation, "RAIDEN WIP Server"
    WScript.Quit 0
End If

answer = MsgBox("Stop the WIP server (PID " & pid & ")?", _
               vbQuestion + vbYesNo, "RAIDEN WIP Server")
If answer <> vbYes Then WScript.Quit 0

shell.Run "taskkill /PID " & pid & " /T /F", 0, True
WScript.Sleep 500

If IsPortListening(8080) Then
    MsgBox "The server on port 8080 could not be stopped." & vbCrLf & _
           "PID " & pid & " may belong to another program - check in Task Manager.", _
           vbExclamation, "RAIDEN WIP Server"
Else
    MsgBox "WIP server stopped.", vbInformation, "RAIDEN WIP Server"
End If

Function IsPortListening(portNum)
    Dim e, l, cs
    IsPortListening = False
    cs = shell.ExpandEnvironmentStrings("%ComSpec%")
    On Error Resume Next
    Set e = shell.Exec(cs & " /c netstat -ano -p tcp | findstr /I ""LISTENING""")
    If Err.Number <> 0 Or Not IsObject(e) Then
        Err.Clear
        On Error GoTo 0
        Exit Function
    End If
    Do While Not e.StdOut.AtEndOfStream
        l = e.StdOut.ReadLine()
        If InStr(l, ":" & portNum & " ") > 0 Then IsPortListening = True
    Loop
    Err.Clear
    On Error GoTo 0
End Function
