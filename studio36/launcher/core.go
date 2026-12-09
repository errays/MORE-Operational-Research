package main

import (
 "crypto/sha256"
 "encoding/hex"
 "fmt"
 "net/url"
 "os"
 "path/filepath"
 "strings"
)

func ensureAsset(root string, data []byte) (string,error) {
 sum:=sha256.Sum256(data)
 dir:=filepath.Join(root,"app",hex.EncodeToString(sum[:8]))
 if err:=os.MkdirAll(dir,0700);err!=nil{return "",err}
 dest:=filepath.Join(dir,"MORE-Studio.html")
 if old,err:=os.ReadFile(dest);err==nil && sha256.Sum256(old)==sum{return dest,nil}
 f,err:=os.CreateTemp(dir,".studio-*.tmp");if err!=nil{return "",err};defer os.Remove(f.Name())
 if _,err=f.Write(data);err!=nil{f.Close();return "",err};if err=f.Close();err!=nil{return "",err}
 if err=os.Rename(f.Name(),dest);err!=nil{return "",err};return dest,nil
}
func fileURL(path string) (string,error) {
 p:=strings.ReplaceAll(path,`\`,"/")
 if len(p)>=3 && p[1]==':' && p[2]=='/' {p="/"+p}
 if !strings.HasPrefix(p,"/") || strings.HasPrefix(p,"//") {return "",fmt.Errorf("local absolute path required")}
 return (&url.URL{Scheme:"file",Path:p}).String(),nil
}
func appArgs(asset,profile string)([]string,error){
 u,err:=fileURL(asset);if err!=nil{return nil,err}
 return []string{"--app="+u,"--user-data-dir="+profile,"--no-first-run","--no-default-browser-check","--window-size=1280,850"},nil
}
