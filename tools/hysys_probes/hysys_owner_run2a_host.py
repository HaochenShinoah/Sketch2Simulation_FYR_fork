"""Render Haochen's personal Run 2a owner. Importing this module cannot launch a run."""

from __future__ import annotations

import ast
import base64
import hashlib
import json
from importlib.metadata import distribution
from pathlib import Path

from tools.hysys_probes import owner_closeout

ROOT = Path(__file__).resolve().parents[2]
RUNS = Path(r"C:\work\S2S_codex_work\runs")
OLD_NOTES = Path(
    r"C:\Users\haoch\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc"
    r"\side-session-notes\local_32b3db0d-3163-4422-8584-e6563abb5390"
)
ASPEN = Path(r"C:\Program Files\AspenTech\Aspen HYSYS V11.0\AspenHysys.exe")
PYTHON = Path(r"C:\Users\haoch\AppData\Local\Python\pythoncore-3.13-64\python.exe")
CLOSEOUT_SHA = "73da442729bbfcac22ed5e81093af5df28fb7a1473585323164cadd91c730bd3"
PLAN_SHA = "ad05beb0a5ab3ca7b47297d4a9155a5ba162a323790b0afe647b36192147bc6c"
SUPERVISOR = "tools/hysys_probes/hysys_run2a_supervisor.py"
SOURCES = (
    SUPERVISOR,
    "tools/hysys_probes/hysys_run2a_control.py",
    "sketch2sim/optim/m2_run6_evidence.py",
    "tools/hysys_probes/hysys_owner_run2a_host.py",
    "tools/hysys_probes/hysys_cs4_run2a_worker.py",
    "tools/hysys_probes/hysys_cs4_run2a_qualification.py",
    "tools/hysys_probes/run2a_linked_controls.py",
    "tools/hysys_probes/owner_closeout.py",
    "tools/hysys_probes/hysys_cs4_run6_conditioned_d1.py",
    "tools/hysys_probes/hysys_cs4_run5_recycle_diagnostic.py",
    "tools/hysys_probes/hysys_cs4_run4_d1.py",
    "tools/hysys_probes/hysys_cs4_srk_beds_oracle.py",
)
ORACLES = {
    "probe11_cs4_oracle.hsc": "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    "probe16_cs4_oracle.hsc": "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
    "probe16_cs4_oracle.json": "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e",
}
PRIVATE_FILES = [
    "registration.json",
    "owner_admitted.json",
    *(
        slot + "_" + step + ".json"
        for slot in ("worker", "generation_1", "postflight")
        for step in ("handoff", "preflight")
    ),
    "stages.jsonl",
    "science.jsonl",
    "lifecycle.jsonl",
    "session.jsonl",
    "worker_package.json",
    "audit.json",
    "activation_census.json",
    "final_census.json",
    "worker_stderr.txt",
    "postflight_stderr.txt",
]
D1_FILES = [
    "base.hsc",
    "d1_record.json",
    "gate_record.json",
    "match_report.json",
    "spec_manifest.json",
]
STUDY_FILES = [
    "spec_manifest.json",
    "variables.json",
    "modelling_register.json",
    "run2a/d0_copy.hsc",
    "run2a/probe16_reference.json",
    "run2a/materials/hysys_com_facts.json",
    "run2a/materials/optim_settings.xlsx",
    "run2a/persistence/reopen_check.hsc",
]
STAGE_SECONDS = {
    "preflight": 155,
    "route_a_custody": 120,
    "start": 582,
    "producer_open": 330,
    "build": 4940,
    "producer_close": 120,
    "saved_custody": 120,
    "reopen": 330,
    "reopened_endpoint": 650,
    "move_held": 120,
    "move_release": 330,
    "move_reads": 360,
    "restore_held": 120,
    "restore_release": 330,
    "restore_reads": 360,
    "reopened_close": 120,
    "quit": 580,
    "postflight": 155,
}
INNER_SECONDS = {
    "d0_recheck": 120,
    "baseline": 120,
    "hot": 330,
    "return": 330,
    "producer_endpoint": 120,
    "producer_c31": 120,
    "producer_evidence": 50,
    "reopen_endpoint": 360,
    "reopen_controls": 120,
    "reopen_c31": 120,
    "reopen_evidence": 50,
}
STAGE_TREE = {
    "build": [s for s in INNER_SECONDS if not s.startswith("reopen_")],
    "reopened_endpoint": [s for s in INNER_SECONDS if s.startswith("reopen_")],
}


def canonical(value):
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def local_programs(root=ROOT):
    """Follow local imports statically. Never import any scientific or operating entry."""
    pending = [root / name for name in SOURCES]
    seen = set()
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        rel = path.relative_to(root)
        for parent in rel.parents:
            init = root / parent / "__init__.py"
            if init.is_file() and init not in seen:
                pending.append(init)
        package = list(rel.parent.parts)
        for item in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
            names = []
            if isinstance(item, ast.Import):
                names = [alias.name for alias in item.names]
            elif isinstance(item, ast.ImportFrom):
                parts = package[: len(package) - item.level + 1] if item.level else []
                if item.module:
                    parts += item.module.split(".")
                names = [".".join(parts)] + [
                    ".".join(parts + [a.name]) for a in item.names
                ]
            for name in names:
                bits = name.split(".")
                if bits[0] not in {"sketch2sim", "tools"} or not all(
                    b.isidentifier() for b in bits
                ):
                    continue
                stem = root.joinpath(*bits)
                for target in (stem.with_suffix(".py"), stem / "__init__.py"):
                    if target.is_file() and target not in seen:
                        pending.append(target)
    return {p.relative_to(root).as_posix(): file_hash(p) for p in sorted(seen)}


_NATIVE = r"""
using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.ComponentModel;
using System.Globalization;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using Microsoft.Win32.SafeHandles;

namespace Run2aOwner {
public static class Win {
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] internal static extern SafeFileHandle CreateFile(
        string path,uint access,uint share,IntPtr sec,uint mode,uint flags,IntPtr template);
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] internal static extern bool CreateDirectory(string path,IntPtr unused);
    [StructLayout(LayoutKind.Sequential)] internal struct FileId {internal ulong volume,low,high;}
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool GetFileInformationByHandleEx(SafeFileHandle file,int kind,out FileId id,int size);
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool GetFileTime(SafeFileHandle file,out long create,out long lastAccess,out long lastWrite);
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool SetFileInformationByHandle(SafeFileHandle file,int kind,ref byte data,int size);
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern SafeFileHandle OpenThread(uint rights,bool inherit,uint tid);
    [DllImport("kernel32.dll")] internal static extern uint GetCurrentThreadId();
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool CancelSynchronousIo(SafeFileHandle thread);
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] internal static extern SafeFileHandle OpenJobObject(uint rights,bool inherit,string name);
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool IsProcessInJob(IntPtr process,SafeFileHandle job,out bool member);
    [StructLayout(LayoutKind.Sequential)] internal struct Accounting { internal long user,kernel,lastUser,lastKernel; internal uint faults,total,active,terminated; }
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool QueryInformationJobObject(SafeFileHandle job,int kind,out Accounting data,int size,out uint bytes);
    [StructLayout(LayoutKind.Sequential)] internal struct Power {internal byte line,flags,percent,status;internal uint age,full;}
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool GetSystemPowerStatus(out Power p);
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern SafeFileHandle CreateToolhelp32Snapshot(uint flags,uint pid);
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)] internal struct Entry {
        internal uint size,usage,pid; internal UIntPtr heap; internal uint module,threads,parent;
        internal int priority; internal uint flags;
        [MarshalAs(UnmanagedType.ByValTStr,SizeConst=260)] internal string image;
    }
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] internal static extern bool Process32First(SafeFileHandle snapshot,ref Entry item);
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)] internal static extern bool Process32Next(SafeFileHandle snapshot,ref Entry item);
    public static double Now {get{return (double)Stopwatch.GetTimestamp()/Stopwatch.Frequency;}}
    public static void Before(double cut){if(double.IsInfinity(cut)||double.IsNaN(cut)||!(Now<cut))throw new TimeoutException("Run 2a original deadline expired.");}
    internal static void Check(bool value){if(!value)throw new Win32Exception(Marshal.GetLastWin32Error());}
    internal static SafeFileHandle Valid(SafeFileHandle value){if(value.IsInvalid){int code=Marshal.GetLastWin32Error();value.Dispose();throw new Win32Exception(code);}return value;}
    public static bool PowerOn(){Power p;Check(GetSystemPowerStatus(out p));return p.line==1;}
    public static string[] Census(string image) {
        var ended=new List<string>();
        using(var snap=Valid(CreateToolhelp32Snapshot(2,0))) {
            var e=new Entry();e.size=(uint)Marshal.SizeOf(typeof(Entry));Check(Process32First(snap,ref e));
            do { if(string.Equals(e.image,image,StringComparison.OrdinalIgnoreCase)) {
                if(e.threads!=0)throw new InvalidOperationException("Active "+image+" PID "+e.pid+" with "+e.threads+" threads.");
                ended.Add(e.pid.ToString(CultureInfo.InvariantCulture));
            }} while(Process32Next(snap,ref e));
            int code=Marshal.GetLastWin32Error();if(code!=18)throw new Win32Exception(code);
        }
        return ended.ToArray();
    }
    public static void MakeDirectory(string path){Check(CreateDirectory(path,IntPtr.Zero));}
    public static string Hex(byte[] bytes){return BitConverter.ToString(bytes).Replace("-","").ToLowerInvariant();}
    internal static string Decimal128(ulong hi,ulong lo){
        // Windows FILE_ID_128 has no sign. Repeated base-10 conversions avoid a floating round trip.
        uint[] w={(uint)(hi>>32),(uint)hi,(uint)(lo>>32),(uint)lo}; var s=new StringBuilder();
        do {ulong c=0; for(int i=0;i<4;i++){ulong n=(c<<32)|w[i]; w[i]=(uint)(n/10); c=n%10;} s.Insert(0,(char)('0'+c));}
        while((w[0]|w[1]|w[2]|w[3])!=0);return s.ToString();
    }
}
internal static class TimeIO {
    // The caller observes the original deadline even if a filesystem operation has not
    // returned. A late open relinquishes its own handle; it cannot admit more work.
    public static T Run<T>(double cut,Func<T> operation) {
        Win.Before(cut);
        object gate=new object();
        bool abandoned=false,done=false;
        T result=default(T);Exception error=null;SafeFileHandle native=null;
        if(!ThreadPool.QueueUserWorkItem(delegate(object unused){
            T value=default(T);Exception failure=null;
            try {
                lock(gate){if(abandoned)return;native=Win.Valid(Win.OpenThread(1,false,Win.GetCurrentThreadId()));}
                Win.Before(cut);value=operation();
            } catch(Exception exc){failure=exc;}
            finally {
                bool discard;
                lock(gate){if(native!=null){native.Dispose();native=null;}discard=abandoned;
                    if(!discard){result=value;error=failure;}done=true;Monitor.PulseAll(gate);}
                if(discard && value is IDisposable)((IDisposable)(object)value).Dispose();
            }
        }))throw new InvalidOperationException("Unable to dispatch bounded owner I/O.");
        lock(gate){
            while(!done && Win.Now<cut)Monitor.Wait(gate,Math.Max(1,Math.Min(20,(int)Math.Ceiling((cut-Win.Now)*1000))));
            if(!done || Win.Now>=cut){
                abandoned=true;if(native!=null)Win.CancelSynchronousIo(native);
                if(done && result is IDisposable)((IDisposable)(object)result).Dispose();
                throw new TimeoutException("Owner I/O was not observed by its original cutoff.");
            }
            if(error!=null)System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(error).Throw();
            return result;
        }
    }
}
public sealed class Job : IDisposable {
    SafeFileHandle handle;
    public Job(string name){handle=Win.Valid(Win.OpenJobObject(4,false,name));}
    public bool Member(long process){bool yes;Win.Check(Win.IsProcessInJob(new IntPtr(process),handle,out yes));return yes;}
    public uint Active(){Win.Accounting a;uint n;Win.Check(Win.QueryInformationJobObject(handle,1,out a,Marshal.SizeOf(typeof(Win.Accounting)),out n));return a.active;}
    public void Dispose(){handle.Dispose();}
}
public sealed class Held : IDisposable {
    readonly FileStream stream;
    public readonly string Path,Device,FileId,MtimeNs,Sha256,Identity;
    public readonly long Size;
    internal Held(string path,FileStream stream,double cut) {
        Path=path;this.stream=stream;
        Win.FileId id;Win.Check(Win.GetFileInformationByHandleEx(stream.SafeFileHandle,18,out id,24));
        long c,a,m;Win.Check(Win.GetFileTime(stream.SafeFileHandle,out c,out a,out m));
        Device=id.volume.ToString(CultureInfo.InvariantCulture);FileId=Win.Decimal128(id.high,id.low);
        Identity=id.volume.ToString("x16")+":"+id.high.ToString("x16")+id.low.ToString("x16");
        MtimeNs=checked((m-116444736000000000L)*100L).ToString(CultureInfo.InvariantCulture);Size=stream.Length;
        using(var sha=SHA256.Create()){
            var buf=new byte[65536];int n;long bytes=0;
            while(true){Win.Before(cut);n=stream.Read(buf,0,buf.Length);if(n==0)break;sha.TransformBlock(buf,0,n,null,0);bytes+=n;}
            if(bytes!=Size)throw new IOException("Length changed under custody.");
            sha.TransformFinalBlock(new byte[0],0,0);Sha256=Win.Hex(sha.Hash);
        }
        Win.Before(cut);
    }
    public string Text(int limit,double cut){return TimeIO.Run(cut,delegate{return ReadText(limit);});}
    string ReadText(int limit){
        // A timed-out reader may still be unwinding when recovery retries the same held file.
        lock(stream){
            if(Size>limit)throw new InvalidDataException("Oversize evidence document.");stream.Position=0;
            using(var r=new StreamReader(stream,new UTF8Encoding(false,true),false,4096,true)){return r.ReadToEnd();}
        }
    }
    public void MarkDelete(){byte remove=1;Win.Check(Win.SetFileInformationByHandle(stream.SafeFileHandle,4,ref remove,1));}
    public void Dispose(){stream.Dispose();}
}
public sealed class Custody : IDisposable {
    readonly Dictionary<string,SafeFileHandle> dirs=new Dictionary<string,SafeFileHandle>(StringComparer.OrdinalIgnoreCase);
    readonly List<Held> files=new List<Held>();
    bool closed;
    static void PathCheck(string path){
        if(string.IsNullOrEmpty(path)||path.Length<4||path[1]!=':'||path[2]!='\\'||path.IndexOf(':',2)>=0||
            path!=System.IO.Path.GetFullPath(path)||path.EndsWith(".",StringComparison.Ordinal)||path.Contains("\""))
            throw new InvalidDataException("Invalid absolute local file path.");
        foreach(var p in path.Substring(3).Split('\\')){
            if(p=="" || p=="." || p==".."||p.EndsWith(" ")||p.EndsWith(".")||String.Equals(p,".env",StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Unexpected path component.");
        }
    }
    void Parents(string path){
        PathCheck(path);var dir=Directory.GetParent(path);if(dir==null)return;
        for(;dir!=null;dir=dir.Parent){
            lock(dirs){if(closed)throw new ObjectDisposedException("Custody");if(dirs.ContainsKey(dir.FullName))continue;}
            var h=Win.Valid(Win.CreateFile(dir.FullName,0x80,3,IntPtr.Zero,3,0x02200000,IntPtr.Zero));
            try{if((File.GetAttributes(dir.FullName)&FileAttributes.ReparsePoint)!=0)throw new IOException("Reparse directory: "+dir.FullName);
                lock(dirs){if(closed)throw new ObjectDisposedException("Custody");if(dirs.ContainsKey(dir.FullName))h.Dispose();else dirs.Add(dir.FullName,h);}
            }catch{h.Dispose();throw;}
        }
    }
    public bool Exists(string path,double cut){
        return TimeIO.Run(cut,delegate{Parents(path);
            try{File.GetAttributes(path);return true;}
            catch(FileNotFoundException){return false;}});
    }
    public void Attempt(string path,double cut){
        TimeIO.Run(cut,delegate{Parents(path);
            if(Directory.GetDirectories(System.IO.Path.GetDirectoryName(path),"x2_run2a_*",SearchOption.TopDirectoryOnly).Length!=0)
                throw new IOException("A previous Run 2a directory remains. Preserve it.");
            Win.Before(cut);Win.MakeDirectory(path);return true;});
    }
    static Held Open(string path,uint access,uint share,double cut){
        var h=Win.Valid(Win.CreateFile(path,access,share,IntPtr.Zero,3,0x00200000,IntPtr.Zero));
        try{if((File.GetAttributes(path)&(FileAttributes.ReparsePoint|FileAttributes.Directory))!=0)throw new IOException("Unexpected file type.");
            var f=new FileStream(h,FileAccess.Read,65536,false);try{return new Held(path,f,cut);}catch{f.Dispose();throw;}}
        catch{h.Dispose();throw;}
    }
    public Held Read(string path,double cut){var f=TimeIO.Run(cut,delegate{Parents(path);return Open(path,0x80000000,1,cut);});files.Add(f);return f;}
    public Held Observe(string path,double cut){return TimeIO.Run(cut,delegate{Parents(path);return Open(path,0x80000000,7,cut);});}
    public Held New(string path,byte[] bytes,bool marker,double cut){
        var file=TimeIO.Run(cut,delegate{return CreateHeld(path,bytes,marker,cut);});files.Add(file);return file;
    }
    Held CreateHeld(string path,byte[] bytes,bool marker,double cut){
        Parents(path);Win.Before(cut); string id;
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.Read,4096,FileOptions.WriteThrough)){
            f.Write(bytes,0,bytes.Length);f.Flush(true);Win.FileId raw;Win.Check(Win.GetFileInformationByHandleEx(f.SafeFileHandle,18,out raw,24));
            id=raw.volume.ToString("x16")+":"+raw.high.ToString("x16")+raw.low.ToString("x16");
        }
        var held=Open(path,marker ? 0x80010000u : 0x80000000u,1,cut);
        try{using(var sha=SHA256.Create()){if(held.Identity!=id||held.Sha256!=Win.Hex(sha.ComputeHash(bytes)))throw new IOException("Exclusive creation lost identity.");}
            return held;}catch{held.Dispose();throw;}
    }
    public void Dispose(){for(int i=files.Count-1;i>=0;i--)files[i].Dispose();
        lock(dirs){closed=true;foreach(var dir in dirs.Values)dir.Dispose();}}
}
public sealed class Journal : IDisposable {
    readonly FileStream file;
    readonly MemoryStream seen=new MemoryStream();
    readonly List<byte> partial=new List<byte>();
    readonly UTF8Encoding utf8=new UTF8Encoding(false,true);
    public readonly string Identity;
    public static Journal Open(string path,double cut){return TimeIO.Run(cut,delegate{return new Journal(path);});}
    Journal(string path){
        file=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite,4096);
        try{Win.FileId id;Win.Check(Win.GetFileInformationByHandleEx(file.SafeFileHandle,18,out id,24));
            Identity=id.volume.ToString("x16")+":"+id.high.ToString("x16")+id.low.ToString("x16");}
        catch{file.Dispose();throw;}
    }
    public string[] Read(double cut){return TimeIO.Run(cut,delegate{return ReadLines(cut);});}
    string[] ReadLines(double cut){
        var lines=new List<string>();var b=new byte[4096];
        while(true){Win.Before(cut);int n=file.Read(b,0,b.Length);if(n==0)break;
            seen.Write(b,0,n); if(seen.Length>1024*1024)throw new InvalidDataException("Oversize stages journal.");
            for(int i=0;i<n;i++){if(b[i]!=10){partial.Add(b[i]);continue;}
                lines.Add(utf8.GetString(partial.ToArray()));partial.Clear();}
        }
        return lines.ToArray();
    }
    public void Seal(Held receipt){
        if(partial.Count!=0 || receipt.Identity!=Identity || seen.Length!=receipt.Size)throw new InvalidDataException("Unsealed stages journal.");
        using(var h=SHA256.Create())if(Win.Hex(h.ComputeHash(seen.ToArray()))!=receipt.Sha256)throw new InvalidDataException("Stage journal prefix changed.");
    }
    public void Dispose(){file.Dispose();seen.Dispose();}
}
public static class Json {
    // PS 5.1 changes unsigned and 128-bit JSON integer literals into Decimal or Double.
    // Transform only unquoted integer tokens of the four named physical-file fields.
    public static string FileIntegers(string text){
        var result=new StringBuilder(text.Length+1024);
        var objects=new Stack<HashSet<string>>();
        int i=0;
        while(i<text.Length){
            char c=text[i];
            if(c=='{')objects.Push(new HashSet<string>(StringComparer.OrdinalIgnoreCase));
            if(c=='}'){if(objects.Count==0)throw new InvalidDataException("Invalid finish nesting.");objects.Pop();}
            if(c!='"'){result.Append(c);i++;continue;}
            int start=i++;bool closed=false;
            while(i<text.Length){char t=text[i++];if(t=='\\'){i++;continue;}if(t=='"'){closed=true;break;}}
            if(!closed)throw new InvalidDataException("Unclosed finish string.");
            string word=text.Substring(start+1,i-start-2);
            result.Append(text,start,i-start);
            int j=i;while(j<text.Length && Char.IsWhiteSpace(text[j]))j++;
            if(j==text.Length || text[j]!=':')continue;
            if(objects.Count==0 || word.IndexOf('\\')>=0 || !objects.Peek().Add(word))throw new InvalidDataException("Duplicate or escaped finish property.");
            if(word!="device"&&word!="file_id"&&word!="size"&&word!="mtime_ns")continue;
            j++;while(j<text.Length&&Char.IsWhiteSpace(text[j]))j++;
            result.Append(text,i,j-i);int first=j;
            while(j<text.Length && text[j]>='0' && text[j]<='9')j++;
            if(j==first || j-first>39 || (j-first>1 && text[first]=='0') ||
               j>=text.Length || (text[j]!=','&&text[j]!='}'&&!Char.IsWhiteSpace(text[j])))
                throw new InvalidDataException("File identity is not a canonical nonnegative JSON integer.");
            result.Append('"').Append(text,first,j-first).Append('"');i=j;
        }
        if(objects.Count!=0)throw new InvalidDataException("Unclosed finish object.");
        return result.ToString();
    }
}
}
"""


_POWERSHELL = r"""
function R2-Bytes($value) {
    return ,([Text.UTF8Encoding]::new($false,$true).GetBytes(($value | ConvertTo-Json -Depth 24 -Compress)))
}
function R2-Check($test, [string]$why) {if (-not $test) {throw $why}}
function R2-Fields($row, [string]$names) {
    R2-Check ($null -ne $row) 'An expected object is missing.'
    $actual=@($row.PSObject.Properties.Name | Sort-Object -CaseSensitive)
    $want=@($names.Split(' ') | Sort-Object -CaseSensitive)
    R2-Check (($actual -join '|') -ceq ($want -join '|')) ('Unexpected fields in '+$names)
}
function R2-Int($v) {
    return ($v -is [int] -or $v -is [long] -or $v -is [uint64] -or $v -is [uint32] -or $v -is [bigint])
}
function R2-Clock($v) {
    return (($v -is [double] -or $v -is [decimal] -or (R2-Int $v)) -and
        -not [double]::IsNaN([double]$v) -and -not [double]::IsInfinity([double]$v))
}
function R2-Bind($row) {
    R2-Check ($row.registration_uuid -ceq $ctx.uuid -and $row.claim_sha256 -ceq $ctx.claim) 'Foreign private registration.'
}
function R2-Held($p, [double]$cut) {
    $item=$ctx.locks[$p]
    if ($null -eq $item) {$item=$ctx.files.Read($p,$cut);$ctx.locks.Add($p,$item)}
    [Run2aOwner.Win]::Before($cut)
    return $item
}
function R2-Record($name,[double]$cut) {
    $item=R2-Held ([IO.Path]::Combine($ctx.batch,$name)) $cut
    $body=$item.Text(134217728,$cut)
    if ($name -ceq 'private_finish.json') {$body=[Run2aOwner.Json]::FileIntegers($body)}
    $value=ConvertFrom-Json -InputObject $body -ErrorAction Stop
    return [pscustomobject]@{file=$item;value=$value}
}
function R2-Census($label,[double]$cut) {
    [Run2aOwner.Win]::Before($cut)
    $ended=@([Run2aOwner.Win]::Census($cfg.census_name))
    $result=[ordered]@{phase=$label; image=$cfg.census_name; active=@(); ended=$ended; monotonic=[Run2aOwner.Win]::Now}
    [Run2aOwner.Win]::Before($cut)
    return $result
}
function R2-Oracles([double]$cut) {
    $results=[ordered]@{}
    foreach ($prop in $cfg.oracles.PSObject.Properties) {
        $f=R2-Held $prop.Name $cut
        $observed=$ctx.files.Observe($prop.Name,$cut)
        try {R2-Check ($f.Sha256 -ceq $prop.Value -and $observed.Sha256 -ceq $f.Sha256 -and
            $observed.Identity -ceq $f.Identity) 'A protected oracle differs.'}
        finally {$observed.Dispose()}
        $results[$prop.Name]=$f.Sha256
    }
    return $results
}
function R2-Control($name,$data,[double]$cut) {
    $p=[IO.Path]::Combine($ctx.batch,$name)
    $written=[S2SOwnerCloseout.Files]::WriteControl($p,(R2-Bytes $data),$cut)
    $held=R2-Held $p $cut
    R2-Check ($held.Identity -ceq $written.CreatedIdentity -and $held.Sha256 -ceq $written.Sha256) 'A control changed during its creation.'
}
function R2-Stages($s,[double]$continuingLimit=[double]::PositiveInfinity) {
    $p=[IO.Path]::Combine($ctx.batch,'stages.jsonl')
    $readEnd=[Math]::Min($continuingLimit,$s.StageEnd)
    [Run2aOwner.Win]::Before($readEnd)
    if ($null -eq $ctx.journal) {
        if (-not $ctx.files.Exists($p,$readEnd)) {return}
        $ctx.journal=[Run2aOwner.Journal]::Open($p,$readEnd)
    }
    foreach ($line in $ctx.journal.Read($readEnd)) {
        [Run2aOwner.Win]::Before([Math]::Min($continuingLimit,$s.StageEnd))
        $row=ConvertFrom-Json -InputObject $line -ErrorAction Stop
        R2-Fields $row 'registration_uuid claim_sha256 event stage started cutoff observed'
        R2-Bind $row
        R2-Check ($ctx.position -lt $cfg.transitions.Count) 'Extra private stage transition.'
        $step=$cfg.transitions[$ctx.position]; $name=[string]$row.stage
        R2-Check (($name -ceq $step[1]) -and ($row.event -ceq $step[0])) 'Stage order or nesting changed.'
        foreach ($v in @($row.started,$row.cutoff,$row.observed)) {R2-Check (R2-Clock $v) 'Missing stage clock.'}
        $start=[double]$row.started; $end=[double]$row.cutoff; $observed=[double]$row.observed
        R2-Check ($ctx.origin -le ($start+0.0000001) -and $observed -ge $start -and $observed -ge $ctx.lastStage -and
            $observed -le [Run2aOwner.Win]::Now -and $observed -lt $end -and $end -le $ctx.main) 'Inconsistent original stage clock.'
        if ($row.event -ceq 'enter') {
            R2-Check ($start -ge ($ctx.lastStage-0.0000001) -and $start -lt $ctx.handoffEnd) 'Stage began after the outgoing deadline or before its handoff.'
            $allowed=[Math]::Min($ctx.main,$start+[double]$step[2])
            if ($ctx.active.Count) {$allowed=[Math]::Min($allowed,$ctx.active.Peek().cutoff)}
            if ($name -ceq 'preflight') {R2-Check ([Math]::Abs($start-$ctx.origin) -le 0.0000001) 'Preflight reset the first-paste clock.'}
            R2-Check ($end -le ($allowed+0.0000001)) 'Private stage enlarged its original bound.'
            $ctx.active.Push($row)
            if ($name -ceq 'postflight') {$ctx.post=$row}
        } else {
            R2-Check ($ctx.active.Count -gt 0) 'Stage left with no active entry.'
            $enter=$ctx.active.Pop()
            R2-Check ($enter.stage -ceq $name -and [double]$enter.started -eq $start -and
                [double]$enter.cutoff -eq $end) 'Stage changed its original clock at close.'
        }
        $ctx.lastStage=$observed; $ctx.position++
        $bound=if ($ctx.active.Count) {[double]$ctx.active.Peek().cutoff} else {$end}
        $ctx.handoffEnd=$bound
        Set-S2SOwnerStage $s ([Math]::Min($ctx.main,$bound))
    }
    [Run2aOwner.Win]::Before([Math]::Min($continuingLimit,$s.StageEnd))
}
function R2-RejectPeer($name,$original,$source,$detail,[double]$cut) {
    [Run2aOwner.Win]::Before($cut)
    $ctx.rejectedPeers.Add([pscustomobject]@{name=$name;sha256=$original.Sha256;file_identity=$original.Identity;
        source=$source.Path;source_sha256=$source.Sha256;message=$detail.Exception.Message})
    $null=$ctx.peerSeen.Add($name)
    $null=$ctx.pendingPeers.Remove($name)
}
function R2-PeerDocument($name,$original,$source,[double]$cut) {
    # Timeouts, sharing violations and failed reads stay eligible. Only invalid bytes held under custody settle a rejection.
    try {$body=$source.Text(134217728,$cut)}
    catch [Text.DecoderFallbackException] {R2-RejectPeer $name $original $source $_ $cut;throw}
    catch [IO.InvalidDataException] {R2-RejectPeer $name $original $source $_ $cut;throw}
    try {return (ConvertFrom-Json -InputObject $body -ErrorAction Stop)}
    catch {R2-RejectPeer $name $original $source $_ $cut;throw}
}
function R2-AuthenticatePeer($name,$row,$registration,$stop) {
    $fields='protocol registration_uuid claim_sha256 registration_sha256 pid birth_filetime stage first_failure_monotonic emergency_cutoff error secondary_failures'
    if($name -ceq 'private_failure.json'){$fields+=' retained_exits terminal_census job_active observed_monotonic owner_stop'}
    R2-Fields $row $fields;R2-Bind $row
    R2-Check ($row.protocol -ceq $cfg.protocol -and $ctx.directPid -gt 0 -and $ctx.directBirth -gt 0 -and
        $ctx.directImage -ieq $cfg.python_image -and (R2-Int $row.pid) -and $row.pid -eq $ctx.directPid -and
        (R2-Int $row.birth_filetime) -and $row.birth_filetime -eq $ctx.directBirth) 'Peer fault differs from the directly held supervisor.'
    if($null -ne $row.registration_sha256){
        R2-Check ($row.registration_sha256 -cmatch '\A[0-9a-f]{64}\z') 'Malformed peer registration reference.'
        $r=$registration.value
        R2-Fields $r 'protocol registration_uuid claim_sha256 slot seq pid birth_filetime image job_name';R2-Bind $r
        R2-Check ($registration.file.Sha256 -ceq $row.registration_sha256 -and
            (-not $ctx.regSha -or $ctx.regSha -ceq $row.registration_sha256) -and $r.protocol -ceq $cfg.protocol -and
            $r.slot -ceq 'supervisor' -and (R2-Int $r.seq) -and $r.seq -eq 0 -and $r.pid -eq $ctx.directPid -and
            $r.birth_filetime -eq $ctx.directBirth -and $r.image -ieq $ctx.directImage -and
            $r.job_name -ceq ('Local\S2SRun2a_'+([guid]$ctx.uuid).ToString('N'))) 'Unauthenticated private fault registration.'
    } else {R2-Check (-not $ctx.regSha) 'Admission already exists but its private fault omits the registration.'}
    $first=$row.first_failure_monotonic;$bound=$row.emergency_cutoff
    R2-Check ((R2-Clock $first) -and (R2-Clock $bound) -and $first -ge $ctx.origin -and
        $first -le [Run2aOwner.Win]::Now -and $bound -gt $first -and
        $bound -le [Math]::Min($ctx.inclusive,[double]$first+250.0) -and
        $row.stage -is [string] -and @($cfg.transitions | Where-Object {$_[1] -ceq $row.stage}).Count -gt 0 -and
        $null -ne $row.error -and $row.secondary_failures -is [array]) 'Invalid private first-fault origin, cutoff or stage.'
    if($name -ceq 'g1_start_timeout.json'){
        R2-Check ($row.stage -ceq 'start' -and $row.error.type -ceq 'G1StartTimeout') 'Unrecognized private startup-watchdog receipt.'
    }
    if($name -ceq 'private_failure.json'){
        R2-Check ((R2-Clock $row.observed_monotonic) -and $row.observed_monotonic -ge $first -and
            $row.observed_monotonic -le [Run2aOwner.Win]::Now) 'Invalid terminal private-failure observation.'
        if($null -ne $row.owner_stop){
            $fields='protocol registration_uuid claim_sha256 registration_sha256 owner_pid owner_birth first_failure_monotonic cutoff reason'
            R2-Fields $row.owner_stop $fields;R2-Fields $stop $fields
            foreach($key in $fields.Split(' ')){
                if($key -cne 'reason'){R2-Check ([object]::Equals($stop.$key,$row.owner_stop.$key)) 'Terminal private stop refers to different personal evidence.'}
            }
            $why='id operation message observed_monotonic'
            R2-Fields $row.owner_stop.reason $why;R2-Fields $stop.reason $why
            foreach($key in $why.Split(' ')){R2-Check ([object]::Equals($stop.reason.$key,$row.owner_stop.reason.$key)) 'Terminal peer changed the original owner cause.'}
        }
    }
}
function R2-PeerEvent($s,[string]$name,[double]$cut) {
    if($ctx.peerSeen.Contains($name)){return}
    $p=[IO.Path]::Combine($ctx.batch,$name)
    if(-not $ctx.files.Exists($p,$cut)){return}
    $null=$ctx.pendingPeers.Add($name)
    $original=R2-Held $p $cut
    $row=R2-PeerDocument $name $original $original $cut
    $registration=$null;$stop=$null
    if($null -ne $row.registration_sha256){
        $regFile=R2-Held ([IO.Path]::Combine($ctx.batch,'registration.json')) $cut
        $registration=[pscustomobject]@{file=$regFile;value=(R2-PeerDocument $name $original $regFile $cut)}
    }
    if($name -ceq 'private_failure.json' -and $null -ne $row.owner_stop){
        $stopFile=R2-Held ([IO.Path]::Combine($ctx.batch,'owner_stop.json')) $cut
        $stop=R2-PeerDocument $name $original $stopFile $cut
    }
    try {R2-AuthenticatePeer $name $row $registration $stop}
    catch {R2-RejectPeer $name $original $original $_ $cut;throw}
    [Run2aOwner.Win]::Before($cut)
    $null=$ctx.peerSeen.Add($name)
    $null=$ctx.pendingPeers.Remove($name)
    $first=[double]$row.first_failure_monotonic;$bound=[double]$row.emergency_cutoff
    $ctx.peerFacts.Add([pscustomobject]@{name=$name;sha256=$original.Sha256;file_identity=$original.Identity;
        first=[double]$first;cutoff=[double]$bound;stage=$row.stage;message=($row.error | ConvertTo-Json -Depth 4 -Compress)})
    Set-S2SOwnerEarlierFault $s ([double]$first)
    # A peer may have an already tighter ceiling. Never move the original failure instant to manufacture it.
    for($n=0;$n -lt $s.EmergencyCuts.Length;$n++){$s.EmergencyCuts[$n]=[Math]::Min($s.EmergencyCuts[$n],[double]$bound)}
    $s.Budget.Shorten($s.EmergencyCuts[3])
    if($null -ne $s.Stderr){$s.Stderr.Earlier($s.EmergencyCuts[3])}
    foreach($w in $s.Writes){$w.job.Shorten($s.EmergencyCuts[3])}
}
function R2-PeerEvents($s,[double]$end,[bool]$recover) {
    foreach($name in @('alarm.json','g1_start_timeout.json','private_failure.json')){
        $cut=if($null -ne $s.EmergencyCuts){[Math]::Min($end,$s.EmergencyCuts[3])}else{$end}
        [Run2aOwner.Win]::Before($cut)
        if($recover){
            Invoke-S2SOwnerRecoveryStep $s ('authenticate private '+$name) $cut {
                param($st,$allowed);R2-PeerEvent $st $name $allowed
            }
        }else{R2-PeerEvent $s $name $cut}
    }
}
function R2-Alarm($s) {
    R2-PeerEvents $s $s.StageEnd $false
    if($ctx.peerFacts.Count){
        $cause=@($ctx.peerFacts | Sort-Object first)[0]
        throw ('Private supervisor reported failure at '+$cause.stage+'. '+$cause.message)
    }
}
function R2-Wait($s,[string]$name) {
    $path=if ($name) {[IO.Path]::Combine($ctx.batch,$name)} else {''}
    while ($true) {
        [Run2aOwner.Win]::Before($s.StageEnd)
        $s.Stderr.ThrowIfFault()
        $exited=$s.Stderr.PollSupervisorExit()
        R2-Alarm $s
        R2-Stages $s
        if ($name -and $ctx.files.Exists($path,$s.StageEnd)) {
            R2-Check (-not $exited) ('Supervisor exited before its live '+$name+' acknowledgment.')
            $continuing=[double]$s.StageEnd
            $target=R2-Record $name $continuing
            # The private publisher flushes its stage entry/leave before the target. Our first journal read may predate both.
            R2-Stages $s $continuing
            [Run2aOwner.Win]::Before([Math]::Min($continuing,$s.StageEnd))
            $s.Stderr.ThrowIfFault()
            R2-Check (-not $s.Stderr.PollSupervisorExit()) ('Supervisor exited while obtaining '+$name+'.')
            return $target
        }
        if ($exited) {R2-Check (-not $name) ('Supervisor exited before '+$name);return}
        [Threading.Thread]::Sleep(10)
    }
}
function R2-ProcessHandoffs($s) {
    $s.Operation='authenticate supervisor registration and named job'
    $reg=R2-Wait $s 'registration.json'; $r=$reg.value
    R2-Check ($ctx.active.Count -eq 1 -and $ctx.active.Peek().stage -ceq 'preflight') 'Supervisor registration arrived outside preflight.'
    R2-Fields $r 'protocol registration_uuid claim_sha256 slot seq pid birth_filetime image job_name';R2-Bind $r
    $ctx.jobName='Local\S2SRun2a_'+([guid]$ctx.uuid).ToString('N')
    R2-Check ($r.protocol -ceq $cfg.protocol -and $r.slot -ceq 'supervisor' -and (R2-Int $r.seq) -and $r.seq -eq 0 -and
        (R2-Int $r.pid) -and $r.pid -eq $ctx.process.Id -and (R2-Int $r.birth_filetime) -and
        [long]$r.birth_filetime -eq $ctx.process.StartTime.ToUniversalTime().ToFileTimeUtc() -and $r.image -ieq $cfg.python_image -and
        $r.job_name -ceq $ctx.jobName) 'Supervisor registration differs from the live direct child.'
    $s.Handles=[S2SOwnerCloseout.Handles]::new($ctx.uuid,$ctx.claim)
    $null=$s.Handles.WitnessStarted('supervisor',$ctx.uuid,$ctx.claim,$ctx.process,$r.pid,$r.birth_filetime,$cfg.python_image,$s.StageEnd)
    Register-S2SOwnerSupervisor $s 'supervisor' $s.StageEnd
    $ctx.job=[Run2aOwner.Job]::new($ctx.jobName)
    R2-Check (-not $ctx.job.Member($ctx.process.Handle.ToInt64())) 'Private supervisor belongs to its worker job.'
    R2-Check (-not $ctx.job.Member([Diagnostics.Process]::GetCurrentProcess().Handle.ToInt64())) 'Owner belongs to the private job.'
    $ctx.regSha=$reg.file.Sha256
    R2-Control 'owner_admitted.json' ([ordered]@{registration_uuid=$ctx.uuid;claim_sha256=$ctx.claim;registration_sha256=$ctx.regSha}) $s.StageEnd
    $seq=0
    foreach ($slot in @('worker','generation_1','postflight')) {
        $seq++;$s.Operation='verify live handoff for '+$slot
        $rec=R2-Wait $s ($slot+'_handoff.json'); $row=$rec.value
        $stage=@('preflight','start','postflight')[$seq-1]
        R2-Check ($ctx.active.Count -gt 0 -and $ctx.active.Peek().stage -ceq $stage) ('Out-of-stage live handoff for '+$slot)
        R2-Fields $row 'registration_uuid claim_sha256 seq slot pid birth_filetime image owner_handle job_member job_name';R2-Bind $row
        $member=$slot -cne 'generation_1'
        $image=if ($member) {$cfg.python_image} else {$cfg.aspen_image}
        R2-Check ((R2-Int $row.seq) -and $row.seq -eq $seq -and $row.slot -ceq $slot -and
            (R2-Int $row.pid) -and (R2-Int $row.birth_filetime) -and (R2-Int $row.owner_handle) -and
            $row.image -ieq $image -and $row.job_member -is [bool] -and $row.job_member -eq $member -and
            $row.job_name -ceq $ctx.jobName) 'Missing or contradictory process role.'
        $s.Handles.Witness($slot,$ctx.uuid,$ctx.claim,$row.owner_handle,$row.pid,$row.birth_filetime,$image,$s.StageEnd)
        R2-Check ($ctx.job.Member([long]$row.owner_handle) -eq $member) ('Actual job membership differs for '+$slot)
        R2-Control ($slot+'_preflight.json') ([ordered]@{registration_uuid=$ctx.uuid;claim_sha256=$ctx.claim;seq=$seq;slot=$slot;handoff_sha256=$rec.file.Sha256}) $s.StageEnd
    }
}
function R2-Evidence($s) {
    $s.Operation='verify closed private finish and hold each named artifact'
    $finish=R2-Wait $s 'private_finish.json';$f=$finish.value
    R2-Fields $f 'protocol registration_uuid claim_sha256 registration_sha256 mode result observed_worker_exit observed_reader_exit generation_exit job_active postflight_started postflight_cutoff finished_monotonic files'
    R2-Bind $f;R2-Fields $f.result 'exit_code purpose_met'
    foreach ($num in @($f.result.exit_code,$f.observed_worker_exit,$f.observed_reader_exit,$f.generation_exit,$f.job_active)) {
        R2-Check ((R2-Int $num) -and $num -ge 0 -and $num -le [uint32]::MaxValue) 'Invalid exit evidence.'
    }
    R2-Check ($f.protocol -ceq $cfg.protocol -and $f.registration_sha256 -ceq $ctx.regSha -and $f.mode -ceq 'ordinary' -and
        $f.result.purpose_met -is [bool] -and $f.result.purpose_met -and $f.result.exit_code -eq 0 -and
        $f.observed_worker_exit -eq 0 -and $f.observed_reader_exit -eq 0 -and $f.generation_exit -eq 0 -and $f.job_active -eq 0 -and
        $ctx.job.Active() -eq 0) 'Private worker, reader, job or qualified result is incomplete.'
    R2-Check ($ctx.position -eq $cfg.transitions.Count -and $ctx.active.Count -eq 0 -and $null -ne $ctx.post) 'Stage journal is incomplete.'
    foreach ($t in @($f.postflight_started,$f.postflight_cutoff,$f.finished_monotonic)) {R2-Check (R2-Clock $t) 'Invalid finish clock.'}
    R2-Check ($f.postflight_started -eq $ctx.post.started -and $f.postflight_cutoff -eq $ctx.post.cutoff -and
        $f.finished_monotonic -ge $ctx.lastStage -and $f.finished_monotonic -lt $s.StageEnd -and
        $f.finished_monotonic -le [Run2aOwner.Win]::Now) 'Finish differs from the observed terminal stage.'
    $expected=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($name in $cfg.private_files) {$null=$expected.Add([IO.Path]::Combine($ctx.batch,$name))}
    foreach ($prop in $cfg.source_pins.PSObject.Properties) {$null=$expected.Add([IO.Path]::Combine($cfg.root,$prop.Name.Replace('/','\')))}
    foreach ($rel in $cfg.evidence) {$null=$expected.Add([IO.Path]::Combine($cfg.root,$rel.Replace('{d1}',$ctx.d1).Replace('/','\')))}
    foreach ($v in $f.files) {
        R2-Fields $v 'path sha256 device file_id size mtime_ns'
        R2-Check ($v.path -is [string] -and $expected.Remove($v.path) -and $v.sha256 -cmatch '\A[0-9a-f]{64}\z') 'Unexpected, missing or repeated private evidence path.'
        $held=R2-Held $v.path $s.StageEnd
        R2-Check ($held.Sha256 -ceq $v.sha256 -and $held.Device -ceq [string]$v.device -and $held.FileId -ceq [string]$v.file_id -and
            $held.MtimeNs -ceq [string]$v.mtime_ns -and [string]$held.Size -ceq [string]$v.size) ('Closed physical file differs: '+$v.path)
    }
    R2-Check ($expected.Count -eq 0) ('Missing private evidence: '+($expected -join ', '))
    $ctx.journal.Seal($ctx.locks[[IO.Path]::Combine($ctx.batch,'stages.jsonl')])
    $audit=R2-Record 'audit.json' $s.StageEnd
    R2-Check ($audit.value.scientific_result -ceq 'qualified' -and (R2-Int $audit.value.paid_evaluations) -and
        $audit.value.paid_evaluations -eq 0) 'Independent replay did not qualify an unpaid D1.'
    $pkg=R2-Record 'worker_package.json' $s.StageEnd
    $plan=$audit.value.registered_plan_sha256
    R2-Check ($plan -is [string] -and $plan -cmatch '\A[0-9a-f]{64}\z' -and $plan -ceq $cfg.plan_sha256 -and
        $pkg.value.producer.route_a_custody.registered_plan_sha256 -ceq $plan -and
        $pkg.value.qualification.reopened.route_a_custody.registered_plan_sha256 -ceq $plan) 'Producer, reopened and independently reconstructed plan identities differ.'
    $ctx.audit=$audit.file.Sha256;$ctx.finish=$finish.file.Sha256;$ctx.private=$f;$ctx.plan=$plan
    R2-Control 'custody_preflight.json' ([ordered]@{registration_uuid=$ctx.uuid;claim_sha256=$ctx.claim;finish_sha256=$ctx.finish}) $s.StageEnd
}
"""

_OWNER = r"""
$origin=$first/[double][Diagnostics.Stopwatch]::Frequency
$preEnd=$origin+155; $main=$origin+10022; $inclusive=$origin+10272
[Run2aOwner.Win]::Before($preEnd)
$uuid=[guid]::NewGuid().ToString('D');$stamp=[datetime]::UtcNow.ToString('yyyyMMddTHHmmssfff',[Globalization.CultureInfo]::InvariantCulture)
$batch=[IO.Path]::Combine($cfg.runs,('x2_run2a_'+$stamp+'_'+([guid]$uuid).ToString('N')))
$ctx=@{origin=$origin;main=$main;inclusive=$inclusive;uuid=$uuid;batch=$batch;position=0;lastStage=$origin;handoffEnd=$preEnd;
    files=[Run2aOwner.Custody]::new();locks=[Collections.Generic.Dictionary[string,object]]::new([StringComparer]::OrdinalIgnoreCase);
    active=[Collections.Generic.Stack[object]]::new();d1=([datetime]::UtcNow.ToString('yyyyMMddTHHmmssZ')+'-'+[guid]::NewGuid().ToString('N').Substring(0,6));
    claim='';regSha=$null;job=$null;journal=$null;marker=$null;post=$null;process=$null;private=$null;
    directPid=0;directBirth=0;directImage=$null;ownerBirth=0;
    peerSeen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal);pendingPeers=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal);
    rejectedPeers=[Collections.Generic.List[object]]::new();
    peerFacts=[Collections.Generic.List[object]]::new();
    markerCleared=$false;reservationHeld=$false;started=$false}
$reservation=[IO.Path]::Combine($cfg.runs,'x2_run2a_reservation.json')
try {
    # Pre-registration failures leave the existing owner's generation untouched.
    R2-Check ($cfg.protocol -ceq 'run2a-owner-v1') 'Invalid personal release protocol.'
    R2-Check (-not $ctx.files.Exists($reservation,$preEnd)) 'Run 2a already has a reservation. Preserve it.'
    foreach ($marker in @($cfg.marker,$cfg.other_marker)){R2-Check (-not $ctx.files.Exists($marker,$preEnd)) 'A HYSYS run marker exists.'}
    $ctx.files.Attempt($batch,$preEnd)
    $s=New-S2SOwnerEvidence ([IO.Path]::Combine($batch,'personal')) $preEnd $inclusive ([IO.Path]::Combine($cfg.runs,('x2_run2a_recovery_'+$uuid)))
    $work={
        param($s)
        try {
        $s.Operation='check original power, census, both markers and protected oracles'
        R2-Check (& $powerCheck) 'AC power could not be confirmed. Connect the charger.'
        $ctx.before=R2-Census 'preflight' $s.StageEnd
        $ctx.oracleBefore=R2-Oracles $s.StageEnd
        $s.Operation='hold all reviewed release inputs, interpreter and simulator image'
        foreach ($p in $cfg.source_pins.PSObject.Properties) {
            $item=R2-Held ([IO.Path]::Combine($cfg.root,$p.Name.Replace('/','\'))) $s.StageEnd
            R2-Check ($item.Sha256 -ceq $p.Value) ('Frozen source differs: '+$p.Name)
        }
        foreach ($p in $cfg.runtime_pins.PSObject.Properties) {
            $item=R2-Held $p.Name $s.StageEnd
            R2-Check ($item.Sha256 -ceq $p.Value) ('Frozen runtime differs: '+$p.Name)
        }
        $releaseRecord=$ctx.files.New([IO.Path]::Combine($batch,'owner_release.json'),$releaseBytes,$false,$s.StageEnd)
        R2-Check ($releaseRecord.Sha256 -ceq $release) 'Archived release manifest differs from the personal payload.'
        $ctx.releaseId=$releaseRecord.Identity
        $s.Operation='reserve one run and create its original owner ticket and marker'
        foreach ($m in @($cfg.marker,$cfg.other_marker)){R2-Check (-not $ctx.files.Exists($m,$s.StageEnd)) 'HYSYS marker appeared during preflight.'}
        $identity=[ordered]@{protocol=$cfg.protocol;registration_uuid=$uuid;attempt_dir=$batch;release_sha256=$release}
        $heldReservation=$ctx.files.New($reservation,(R2-Bytes $identity),$false,$s.StageEnd)
        $ctx.reservationHeld=$true
        $me=[Diagnostics.Process]::GetCurrentProcess()
        $ctx.ownerBirth=$me.StartTime.ToUniversalTime().ToFileTimeUtc()
        $t=[ordered]@{protocol=$cfg.protocol;registration_uuid=$uuid;origin_qpc=[long]$first;qpc_frequency=[Diagnostics.Stopwatch]::Frequency;
            origin_utc=$originalUtc;owner_pid=$PID;owner_birth=$ctx.ownerBirth;owner_image=$me.MainModule.FileName;
            root=$cfg.root;attempt_dir=$batch;release_sha256=$release;source_pins=$cfg.source_pins;d1_run_id=$ctx.d1;
            python_image=$cfg.python_image;aspen_image=$cfg.aspen_image;marker_path=$cfg.marker;reservation_sha256=$heldReservation.Sha256}
        $ticketPath=[IO.Path]::Combine($batch,'owner_ticket.json')
        $ticket=$ctx.files.New($ticketPath,(R2-Bytes $t),$false,$s.StageEnd); $ctx.claim=$ticket.Sha256
        $mark=[ordered]@{};foreach($k in $identity.Keys){$mark[$k]=$identity[$k]};$mark.claim_sha256=$ctx.claim
        $ctx.marker=$ctx.files.New($cfg.marker,(R2-Bytes $mark),$true,$s.StageEnd)
        R2-Check (-not $ctx.files.Exists($cfg.other_marker,$s.StageEnd)) 'The second HYSYS marker appeared at admission.'
        $ctx.admission=R2-Census 'admission' $s.StageEnd
        R2-Check (& $powerCheck) 'AC power was lost before supervisor start.'
        $s.Operation='start and immediately attach the direct private supervisor'
        $info=[Diagnostics.ProcessStartInfo]::new()
        $info.FileName=$cfg.python_image;$info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.WorkingDirectory=$cfg.root
        $info.Arguments='-I -B -S "'+$cfg.supervisor+'" supervise "'+$ticketPath+'" '+$ctx.claim
        $info.EnvironmentVariables['__PYVENV_LAUNCHER__']=$cfg.venv_python
        $s.Stderr=[S2SOwnerCloseout.RawStderr]::Prepare($info,[IO.Path]::Combine($batch,'supervisor.stderr.bin'),$s.StageEnd,$s.InclusiveEnd)
        [Run2aOwner.Win]::Before($s.StageEnd)
        $proc=[Diagnostics.Process]::new();$proc.StartInfo=$info;$ctx.process=$proc
        if(-not $proc.Start()){throw 'Private process did not start.'}
        $ctx.started=$true;$s.Stderr.Attach($proc)
        $ctx.directPid=$proc.Id;$ctx.directBirth=$proc.StartTime.ToUniversalTime().ToFileTimeUtc();$ctx.directImage=$proc.MainModule.FileName
        R2-ProcessHandoffs $s
        R2-Evidence $s
        $s.Operation='observe the actual supervisor exit, job zero, oracle hashes and fresh host census'
        R2-Wait $s ''
        R2-Check ($ctx.job.Active() -eq 0) 'Private job became active after the reader closed.'
        $ctx.after=R2-Census 'postflight' $s.StageEnd
        $ctx.oracleAfter=R2-Oracles $s.StageEnd
        R2-Check (-not $ctx.files.Exists($cfg.other_marker,$s.StageEnd)) 'Conflicting second marker after native work.'
        Confirm-S2SOwnerEvidence $s ([string[]]@('supervisor','worker','generation_1','postflight')) 'supervisor' $s.StageEnd 'worker'
        $exits=$s.Proof.exits
        R2-Check ($exits['supervisor'] -eq $ctx.private.result.exit_code -and $exits['worker'] -eq $ctx.private.observed_worker_exit -and
            $exits['postflight'] -eq $ctx.private.observed_reader_exit -and $exits['generation_1'] -eq $ctx.private.generation_exit) 'Actual witnessed exits differ from the independent finish.'
        } catch {
            $deadline=[Math]::Min($s.StageEnd,$ctx.main)
            if ([Run2aOwner.Win]::Now -ge $deadline) {Set-S2SOwnerEarlierFault $s $deadline}
            throw
        }
    }
    $emergency={
        param($s,$cuts)
        if ($ctx.claim -and $ctx.started) {
            # A fault may already be on disk even though a local error won the first poll.
            R2-PeerEvents $s $cuts[3] $true
            Invoke-S2SOwnerRecoveryStep $s 'send registered stop to private supervisor' $cuts[3] {
                param($s,$cut)
                $first=[Math]::Min([double]$s.Primary.monotonic,[Math]::Min([double]$s.EarlierFault,$s.StageEnd))
                Set-S2SOwnerEarlierFault $s $first
                $cut=[Math]::Min($cut,$s.EmergencyCuts[3])
                $message=[string]$s.Primary.exceptions[0].message
                if([string]::IsNullOrWhiteSpace($message)){$message=[string]$s.Primary.operation}
                $why=[ordered]@{id=$s.Primary.id;operation=$s.Primary.operation;message=$message;observed_monotonic=$s.Primary.monotonic}
                R2-Control 'owner_stop.json' ([ordered]@{protocol=$cfg.protocol;registration_uuid=$ctx.uuid;claim_sha256=$ctx.claim;
                    registration_sha256=$ctx.regSha;owner_pid=$PID;owner_birth=$ctx.ownerBirth;first_failure_monotonic=$first;cutoff=$cut;reason=$why}) $cut
            }
            Invoke-S2SOwnerRecoveryStep $s 'observe retained private exit within the original emergency tail' $cuts[3] {
                param($s,$cut)
                $health=@{capture=$true;registry=$true;exit=$false}
                do {
                    R2-PeerEvents $s $cut $true
                    $limit=[Math]::Min($cut,$s.EmergencyCuts[3])
                    [Run2aOwner.Win]::Before($limit)
                    if($health.capture){
                        Invoke-S2SOwnerRecoveryStep $s 'poll original private stderr and exit' $limit {
                            param($st,$allowed)
                            try {$health.exit=$st.Stderr.PollSupervisorExit();$st.Stderr.ThrowIfFault()}
                            catch {$health.capture=$false;throw}
                        }
                    }
                    if($health.registry -and $null -ne $s.Handles){
                        Invoke-S2SOwnerRecoveryStep $s 'observe retained role exits' $limit {
                            param($st,$allowed)
                            try {$st.Handles.ObserveAvailable($allowed)}catch{$health.registry=$false;throw}
                        }
                    }
                    if($health.exit -or (-not $health.capture -and @($ctx.peerFacts | Where-Object {$_.name -ceq 'private_failure.json'}).Count)){
                        # This final read follows the OS exit observation. A terminal file may have appeared between polls.
                        R2-PeerEvents $s $limit $true
                        if($ctx.pendingPeers.Count -eq 0){break}
                    }
                    [Run2aOwner.Win]::Before([Math]::Min($limit,$s.EmergencyCuts[3]))
                    [Threading.Thread]::Sleep(10)
                }while($true)
            }
        }
    }
    $deliver={
        param($s,$cuts)
        $cut=[double]$cuts[3]
        $result=[ordered]@{protocol=$cfg.protocol;registration_uuid=$uuid;claim_sha256=$ctx.claim;attempt_dir=$batch;
            complete=$false;marker_cleared=$ctx.markerCleared;first_failure=$s.Primary;stage_count=$ctx.position;
            earliest_failure_monotonic=$s.EarlierFault;emergency_cutoffs=@($s.EmergencyCuts);private_fault_receipts=$ctx.peerFacts.ToArray();
            invalid_private_fault_receipts=$ctx.rejectedPeers.ToArray();unclassified_private_fault_receipts=@($ctx.pendingPeers | Sort-Object);
            observed_processes=@(Get-S2SObservedProcesses $s);stderr=(Get-S2SOwnerStderrStatus $s)}
        $null=[S2SOwnerCloseout.Files]::WriteNew([IO.Path]::Combine($batch,'personal_incomplete.json'),(R2-Bytes $result),$cut)
    }
    $publish={
        param($guard)
        $s.Operation='publish and independently observe the registered personal exit receipt'
        $rows=@($guard.proof.processes.Values | ForEach-Object {
            [ordered]@{slot=$_.Slot;pid=$_.Pid;birth=$_.BirthFileTime;exit=$_.ActualExit;observed=$_.ExitObservation;image=$_.ObservedImage}
        })
        $data=[ordered]@{protocol=$cfg.protocol;registration_uuid=$uuid;claim_sha256=$ctx.claim;registration_sha256=$ctx.regSha;
            release_sha256=$release;release_identity=$ctx.releaseId;d1_run_id=$ctx.d1;attempt_dir=$batch;exit_code=0;scientific_result='qualified';paid_evaluations=0;
            original_marker_identity=$ctx.marker.Identity;original_marker_sha256=$ctx.marker.Sha256;
            original_marker_base64=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($ctx.marker.Text(32768,$guard.CurrentCutoff)));
            private_finish_sha256=$ctx.finish;audit_sha256=$ctx.audit;registered_plan_sha256=$ctx.plan;
            supervisor_stderr_sha256=$guard.proof.stderr.Sha256;supervisor_stderr_bytes=$guard.proof.stderr.Bytes;
            processes=$rows;job_active=$ctx.job.Active();origin_qpc=[long]$first;postflight_cutoff=$guard.CurrentCutoff;census=$ctx.after;oracles=$ctx.oracleAfter}
        R2-Check ($data.job_active -eq 0 -and $rows.Count -eq 4) 'Final private process evidence changed.'
        $exitPath=[IO.Path]::Combine($batch,'owner_exit.json')
        $receipt=$guard.WriteReceipt($exitPath,(R2-Bytes $data))
        $independent=$ctx.files.Observe($exitPath,$guard.CurrentCutoff)
        try {
            R2-Check ($independent.Identity -ceq $receipt.CreatedIdentity -and $independent.Sha256 -ceq $receipt.Sha256 -and
                $independent.Size -eq $receipt.Bytes) 'Closed owner exit receipt identity or bytes differ.'
            $observed=[Run2aOwner.Win]::Now;$guard.Check()
            $observation=[ordered]@{registration_uuid=$uuid;claim_sha256=$ctx.claim;owner_exit_identity=$independent.Identity;
                owner_exit_sha256=$independent.Sha256;observed_monotonic=$observed;cutoff=$guard.CurrentCutoff}
            $null=$guard.WriteReceipt([IO.Path]::Combine($batch,'publication_observation.json'),(R2-Bytes $observation))
            $guard.BeforeMarkerDecision()
            $s.Operation='clear only the positively identified original marker handle'
            $mark=$ctx.files.Observe($cfg.marker,$guard.CurrentCutoff)
            try {
                $bound=ConvertFrom-Json -InputObject ($mark.Text(32768,$guard.CurrentCutoff)) -ErrorAction Stop
                R2-Check ($bound.protocol -ceq $cfg.protocol -and $bound.registration_uuid -ceq $uuid -and
                    $bound.claim_sha256 -ceq $ctx.claim -and $bound.release_sha256 -ceq $release -and $bound.attempt_dir -ceq $batch -and
                    $mark.Identity -ceq $ctx.marker.Identity -and $mark.Sha256 -ceq $ctx.marker.Sha256 -and
                    -not $ctx.files.Exists($cfg.other_marker,$guard.CurrentCutoff)) 'Marker identity changed or another marker appeared.'
            } finally {$mark.Dispose()}
            $guard.Check()
            $ctx.marker.MarkDelete();$ctx.marker.Dispose();$ctx.markerCleared=$true
            $guard.Check()
            R2-Check (-not $ctx.files.Exists($cfg.marker,$guard.CurrentCutoff)) 'Verified marker deletion is still pending.'
            $cleanup=[ordered]@{registration_uuid=$uuid;claim_sha256=$ctx.claim;owner_exit_sha256=$receipt.Sha256;
                marker_path=$cfg.marker;marker_identity=$ctx.marker.Identity;marker_sha256=$ctx.marker.Sha256;cleared=$true;observed_monotonic=[Run2aOwner.Win]::Now}
            $null=$guard.WriteReceipt([IO.Path]::Combine($batch,'owner_cleanup.json'),(R2-Bytes $cleanup))
        } finally {$independent.Dispose()}
    }
    Invoke-S2SOwnerCloseout $s $work $emergency $deliver $publish
    R2-Check ($null -ne $s.Release -and $s.Release.published) 'Personal publication was not observed within its deadline.'
    [Console]::Out.WriteLine('Run 2a supervisor exit 0. Independently observed closed publication. Registered log '+$batch)
} catch {
    $detail=$_.Exception.Message
    $where=if ($null -ne $s -and $null -ne $s.Primary) {$s.Primary.operation} elseif ($null -ne $s) {$s.Operation} else {'before private admission'}
    $exitText='No independently witnessed private supervisor exit code.'
    if($null -ne $s -and $null -ne $s.Handles){
        foreach($row in $s.Handles.Observed){if($row.Slot -ceq 'supervisor'){$exitText='Observed private supervisor exit '+$row.ActualExit+'.'}}
    }
    [Console]::Error.WriteLine('Run 2a incomplete at '+$where+'. '+$detail+' '+$exitText+' Preserve the registration and evidence. Do not repeat the paste. Attempt '+$batch)
    throw
} finally {
    if ($null -ne $ctx.journal) {$ctx.journal.Dispose()}
    if ($null -ne $ctx.job) {$ctx.job.Dispose()}
    if ($null -ne $ctx.process) {$ctx.process.Dispose()}
    $ctx.files.Dispose()
}
"""

_DONORS = [
    "logs/codex_work/reviews/x72_full_cs4_inputs/spec_manifest_candidate.json",
    "logs/codex_work/reviews/x72_full_cs4_inputs/variables_candidate.json",
    "logs/codex_work/reviews/cs4_qualification_register/modelling_register.json",
    "sketch2sim/optim/hysys/hysys_com_facts.json",
    "sketch2sim/optim/settings/optim_settings.xlsx",
    "runs/m1_cs4/run6/probe16_reference.json",
    "runs/m1_cs4/d0/20261128T223211Z-aa7563/completed.hsc",
    "runs/m1_cs4/d0/20261128T223211Z-aa7563/d0_record.json",
    "runs/m1_cs4/fork/outputs/Toluene Hydrodealkylation.hsc",
    "runs/m1_cs4/fork/logs/step7_unit_view.json",
    "runs/m1_cs4/fork/logs/step9_topology.json",
    "tools/hysys_probes/results/run2_20261128_223209.jsonl",
    "tests/optim/fixtures/cs4_inputs/design_basis.json",
    "tests/optim/fixtures/cs4/cs4_completion.json",
    "tools/hysys_probes/results/probe16_20261129_203638.jsonl",
]


def transitions():
    rows = []
    for top, width in STAGE_SECONDS.items():
        rows.append(["enter", top, width])
        for inner in STAGE_TREE.get(top, []):
            rows.extend(
                [event, inner, INNER_SECONDS[inner]] for event in ("enter", "leave")
            )
        rows.append(["leave", top, width])
    return rows


def _runtime():
    paths = {
        PYTHON,
        ASPEN,
        PYTHON.parent / "python313.dll",
        ROOT / ".venv/Scripts/python.exe",
        ROOT / ".venv/pyvenv.cfg",
    }
    # Record the installed library identities used by the planner, Excel reader and COM.
    # These include package metadata/version evidence and each selected distribution's
    # native extension/dll. Local planning modules come from the frozen source closure.
    for name in (
        "pydantic",
        "pydantic-core",
        "openpyxl",
        "et-xmlfile",
        "pywin32",
        "typing-extensions",
        "typing-inspection",
        "annotated-types",
        "numpy",
        "scipy",
    ):
        package = distribution(name)
        if package.files is None:
            raise ValueError(f"Missing installed distribution record for {name}")
        for entry in package.files:
            path = Path(package.locate_file(entry)).resolve()
            if not path.is_relative_to(ROOT / ".venv"):
                continue
            if path.name in {"METADATA", "RECORD"} or path.suffix.lower() in {
                ".dll",
                ".pyd",
            }:
                paths.add(path)
    return {str(p): file_hash(p) for p in sorted(paths)}


def release_config():
    pins = local_programs()
    reviewed = {
        SUPERVISOR: "e2c8f9eb76ea7cc42cf8ef70233792ece5362ef39ab87a8f3a7307654cab93b2",
        "tools/hysys_probes/hysys_run2a_control.py": "7f7b15edd777a572b8495553901bdaf0c3137fc6b0392f95249621cc6d39656e",
        "tools/hysys_probes/owner_closeout.py": CLOSEOUT_SHA,
        "tools/hysys_probes/run2a_linked_controls.py": "8599180cb8f5a0ce7944daf0a49db005602fa69634d80ec3aafc2edc269140ab",
        "tools/hysys_probes/hysys_cs4_run2a_worker.py": "456e7ac0723658291c9d3d01e872dbef85681f5e735ab28e3738b9c02a15ad70",
        "tools/hysys_probes/hysys_cs4_run2a_qualification.py": "76034785520563e113611969d0a2f1d0cfab111d4566097470e477a70d305854",
        "sketch2sim/optim/m2_run6_evidence.py": "9d7461b21a2052f20964efc185ca0ebdc60b8821e2779a28ea414d989dabd93e",
    }
    for name, sha in reviewed.items():
        if pins[name] != sha:
            raise ValueError(f"Reviewed release component differs: {name}")
    pins.update({p: file_hash(ROOT / p) for p in _DONORS})
    study = "runs/cs4_full_study/"
    return {
        "protocol": "run2a-owner-v1",
        "root": str(ROOT),
        "runs": str(RUNS),
        "marker": str(OLD_NOTES / "HYSYS_RUN_IN_PROGRESS.md"),
        "other_marker": str(ROOT / "logs/codex_notes/HYSYS_RUN_IN_PROGRESS.md"),
        "aspen_image": str(ASPEN),
        "python_image": str(PYTHON),
        "venv_python": str(ROOT / ".venv/Scripts/python.exe"),
        "supervisor": str(ROOT / SUPERVISOR),
        "census_name": ASPEN.name,
        "source_pins": pins,
        "runtime_pins": _runtime(),
        "oracles": {
            str(ROOT / "tools/hysys_probes/results" / name): sha
            for name, sha in ORACLES.items()
        },
        "transitions": transitions(),
        "private_files": PRIVATE_FILES,
        "plan_sha256": PLAN_SHA,
        "evidence": [study + name for name in STUDY_FILES]
        + [study + "d1/{d1}/" + name for name in D1_FILES],
    }


def _render(config, power_check):
    data = canonical(config)
    encoded = base64.b64encode(data).decode("ascii")
    return (
        "param([long]$first,[string]$originalUtc)\n$ErrorActionPreference='Stop'\n"
        "$ProgressPreference='SilentlyContinue'\n"
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n"
        "$release='" + digest(data) + "'\n"
        "$releaseBytes=[Convert]::FromBase64String('"
        + encoded
        + "')\n$cfg=ConvertFrom-Json -InputObject ([Text.Encoding]::UTF8.GetString($releaseBytes)) -ErrorAction Stop\n"
        + owner_closeout.powershell_source()
        + "\nAdd-Type -ErrorAction Stop -TypeDefinition @'\n"
        + _NATIVE
        + "\n'@\n"
        + "$powerCheck={"
        + power_check
        + "}\n"
        + _POWERSHELL
        + _OWNER
    ).encode("utf-8")


def render_release():
    """Produce the bytes only. Issuing the reviewed payload and a host launch are distinct."""
    return _render(release_config(), "[Run2aOwner.Win]::PowerOn()")


def one_line(path, sha):
    """Use the original paste's QPC in a fresh Windows PowerShell owner from either shell."""
    if (
        not path.is_absolute()
        or not sha.isascii()
        or len(sha) != 64
        or any(c not in "0123456789abcdef" for c in sha)
    ):
        raise ValueError("An absolute payload path and canonical SHA-256 are required.")
    quoted = str(path).replace("'", "''")
    # The outer shell neither reads a script as code nor supplies a custom private process.
    # A fresh owner also prevents cached Add-Type definitions from an earlier paste.
    child = (
        "$ErrorActionPreference='Stop';try{$first=[long]__TICKS__;"
        "$utc='__ORIGINAL_UTC__';$f=[IO.File]::OpenRead('" + quoted + "');"
        "try{$h=[Security.Cryptography.SHA256]::Create();"
        "try{$pin=[BitConverter]::ToString($h.ComputeHash($f)).Replace('-','').ToLowerInvariant();"
        "if($pin -cne '" + sha + "'){throw 'Run 2a personal payload SHA-256 differs.'};"
        "$f.Position=0;$r=[IO.StreamReader]::new($f,[Text.UTF8Encoding]::new($false,$true),$false,4096,$true);"
        "try{$body=$r.ReadToEnd()}finally{$r.Dispose()};"
        "& ([ScriptBlock]::Create($body)) $first $utc}finally{$h.Dispose()}}finally{$f.Dispose()}}"
        "catch{[Console]::Error.WriteLine('Run 2a owner stopped. '+$_.Exception.Message);exit 1}"
    )
    # Keep the actual payload pathname and expected SHA legible in the paste.
    quoted_bootstrap = child.replace("'", "''")
    return (
        "& { $first=[long][Diagnostics.Stopwatch]::GetTimestamp();"
        "$utc=[datetime]::UtcNow.ToString('o',[Globalization.CultureInfo]::InvariantCulture);"
        "$ErrorActionPreference='Stop';$code='"
        + quoted_bootstrap
        + "'.Replace('__TICKS__',$first.ToString([Globalization.CultureInfo]::InvariantCulture)).Replace('__ORIGINAL_UTC__',$utc);"
        "$i=[Diagnostics.ProcessStartInfo]::new();$i.FileName=[IO.Path]::Combine([Environment]::SystemDirectory,'WindowsPowerShell\\v1.0\\powershell.exe');"
        "$i.Arguments='-NoLogo -NoProfile -NonInteractive -InputFormat Text -OutputFormat Text -EncodedCommand '+[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($code));"
        "$i.UseShellExecute=$false;$i.CreateNoWindow=$true;$i.RedirectStandardOutput=$true;$i.RedirectStandardError=$true;"
        "$p=[Diagnostics.Process]::Start($i);try{$out=$p.StandardOutput.ReadToEndAsync();$err=$p.StandardError.ReadToEndAsync();"
        "$outerCutoff=$first+[long]10272*[Diagnostics.Stopwatch]::Frequency;"
        "$left={[int][Math]::Max(0,[Math]::Floor(1000*(($outerCutoff-[Diagnostics.Stopwatch]::GetTimestamp())/[double][Diagnostics.Stopwatch]::Frequency)))};"
        "if(-not $p.WaitForExit((& $left)) -or -not $out.Wait((& $left)) -or -not $err.Wait((& $left))){"
        "throw 'Outer console did not observe the complete return by the original limit. Preserve evidence and check the registered inner publication.'};"
        "$innerExit=$p.ExitCode;$innerOut=$out.Result;$innerErr=$err.Result;$observed=[Diagnostics.Stopwatch]::GetTimestamp();"
        "if($observed -ge $outerCutoff){"
        "if($innerOut){[Console]::Error.WriteLine('Earlier inner-owner output, observed late by this console: '+$innerOut.TrimEnd())};"
        "if($innerErr){[Console]::Error.WriteLine('Earlier inner-owner diagnostic: '+$innerErr.TrimEnd())};"
        "throw 'Outer console observation was late. The original inner publication remains separately auditable. Keep the registered evidence and do not repeat the paste.'};"
        "[Console]::Out.Write($innerOut);[Console]::Error.Write($innerErr);"
        "if($innerExit -ne 0){throw ('Run 2a personal owner exit '+$innerExit+'. Preserve evidence. Do not repeat the paste.')}}finally{$p.Dispose()} }"
    )
