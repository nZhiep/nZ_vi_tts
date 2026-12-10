' Mo Doc Viet KHONG hien cua so console: chay app.py bang pyw (hoac pythonw / py an).
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
Function Chay(exe)
  On Error Resume Next
  Err.Clear
  ' Kieu cua so phai la 1 (binh thuong): pyw/pythonw khong co console, nhung kieu 0 (an) se lay mat luon cua so app.
  sh.Run exe & " """ & dir & "\app.py""", 1, False
  Chay = (Err.Number = 0)
  On Error GoTo 0
End Function
If Not Chay("pyw") Then
  If Not Chay("pythonw") Then
    If Not Chay("py") Then
      MsgBox "Chua co Python. Cai Python 3.10 tro len tu python.org (tick Add python.exe to PATH).", 48, "Doc Viet"
    End If
  End If
End If
