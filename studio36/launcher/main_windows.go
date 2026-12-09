package main

import (
 _ "embed"
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "syscall"
 "unsafe"
)

//go:embed studio.html
var studio []byte

func message(s string){
 title,_:=syscall.UTF16PtrFromString("MORE Studio Desktop 3.6 RC1")
 body,_:=syscall.UTF16PtrFromString(s)
 syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0,uintptr(unsafe.Pointer(body)),uintptr(unsafe.Pointer(title)),0x10)
}
func edgePath() (string,error) {
 for _,root:=range []string{os.Getenv("ProgramFiles(x86)"),os.Getenv("ProgramFiles"),os.Getenv("LOCALAPPDATA")} {
  if root=="" {continue}; p:=filepath.Join(root,"Microsoft","Edge","Application","msedge.exe")
  if fi,err:=os.Stat(p);err==nil && !fi.IsDir(){return p,nil}
 }
 if p,err:=exec.LookPath("msedge.exe");err==nil{return p,nil}
 return "",fmt.Errorf("Microsoft Edge est introuvable. Installez Edge, puis relancez MORE Studio.")
}
func run() error {
 root:=os.Getenv("LOCALAPPDATA");if root==""{return fmt.Errorf("LOCALAPPDATA indisponible")}
 root=filepath.Join(root,"MORE Studio Desktop 3.6 RC1")
 asset,err:=ensureAsset(root,studio);if err!=nil{return err}
 edge,err:=edgePath();if err!=nil{return err}
 profile:=filepath.Join(root,"EdgeProfile")
 if err=os.MkdirAll(profile,0700);err!=nil{return err}
 args,err:=appArgs(asset,profile);if err!=nil{return err}
 cmd:=exec.Command(edge,args...);cmd.SysProcAttr=&syscall.SysProcAttr{HideWindow:true};if err=cmd.Start();err!=nil{return err};return cmd.Process.Release()
}
func main(){if err:=run();err!=nil{message("Impossible de démarrer MORE Studio.\n\n"+err.Error())}}
