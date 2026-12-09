package main
import(
 _ "embed"
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "syscall"
 "unsafe"
)
//go:embed launcher.exe
var app []byte
func box(s string,flags uintptr)uintptr{
 t,_:=syscall.UTF16PtrFromString("MORE Studio Desktop 3.6 RC1 — Installation")
 b,_:=syscall.UTF16PtrFromString(s)
 r,_,_:=syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0,uintptr(unsafe.Pointer(b)),uintptr(unsafe.Pointer(t)),flags);return r
}
func install()(string,error){
 root:=os.Getenv("LOCALAPPDATA");if root==""{return "",fmt.Errorf("LOCALAPPDATA indisponible")}
 dir:=filepath.Join(root,"Programs","MORE Studio Desktop 3.6 RC1");if err:=os.MkdirAll(dir,0700);err!=nil{return "",err}
 dest:=filepath.Join(dir,"MORE-Studio-Desktop.exe")
 f,err:=os.CreateTemp(dir,"more-*.tmp");if err!=nil{return "",err};defer os.Remove(f.Name())
 if _,err=f.Write(app);err!=nil{f.Close();return "",err};if err=f.Close();err!=nil{return "",err};if err=os.Rename(f.Name(),dest);err!=nil{return "",err}
 ps:=`$ErrorActionPreference='Stop'; $ws=New-Object -ComObject WScript.Shell; $dirs=@([Environment]::GetFolderPath('DesktopDirectory'),[Environment]::GetFolderPath('Programs')); foreach($d in $dirs){if(-not $d){throw 'Shortcut directory unavailable'}; $s=$ws.CreateShortcut((Join-Path $d 'MORE Studio Desktop 3.6 RC1.lnk')); $s.TargetPath=$env:MORE_STUDIO_TARGET; $s.WorkingDirectory=[IO.Path]::GetDirectoryName($env:MORE_STUDIO_TARGET); $s.Description='MORE Studio Desktop 3.6.0-rc1 - Research preview'; $s.Save()}`
 cmd:=exec.Command(filepath.Join(os.Getenv("SystemRoot"),"System32","WindowsPowerShell","v1.0","powershell.exe"),"-NoProfile","-NonInteractive","-Command",ps);cmd.Env=append(os.Environ(),"MORE_STUDIO_TARGET="+dest);cmd.SysProcAttr=&syscall.SysProcAttr{HideWindow:true};if out,err:=cmd.CombinedOutput();err!=nil{return dest,fmt.Errorf("Raccourcis non créés : %v\n%s",err,out)};return dest,nil
}
func main(){if box("Installer MORE Studio Desktop 3.6.0-rc1 (aperçu de recherche) pour votre compte Windows ?\n\nMicrosoft Edge doit être installé. Aucun droit administrateur requis.",0x24)!=6{return};path,err:=install();if err!=nil{box("Installation incomplète.\n"+err.Error()+"\n"+path,0x30);return};if box("Installation terminée. Raccourcis créés sur le Bureau et dans le menu Démarrer.\n\nOuvrir MORE Studio maintenant ?",0x24)==6{c:=exec.Command(path);c.SysProcAttr=&syscall.SysProcAttr{HideWindow:true};if e:=c.Start();e!=nil{box(e.Error(),0x10)}else{_ = c.Process.Release()}}}
