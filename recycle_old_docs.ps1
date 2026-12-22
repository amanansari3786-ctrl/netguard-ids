Add-Type -AssemblyName Microsoft.VisualBasic
$files = @(
  'C:\Users\amana\Desktop\Browser_History_Forensics_Presentation.pptx',
  'C:\Users\amana\Desktop\BROWSER_HISTORY_FORENSICS_REPORT_ACADEMIC.docx',
  'C:\Users\amana\Desktop\Project_Report_Final.docx',
  'C:\Users\amana\Browser-History-Forensics-WORK\College_Submission\Project_Report.docx',
  'C:\Users\amana\BHF_DEV_ARCHIVE\Browser-History-Forensics-Project-Report.docx'
)
foreach ($f in $files) {
  if (Test-Path -LiteralPath $f) {
    [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($f, [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs, [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)
    Write-Output ('RECYCLED: ' + $f)
  } else {
    Write-Output ('MISSING: ' + $f)
  }
}
