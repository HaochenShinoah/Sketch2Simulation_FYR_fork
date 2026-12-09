"""Windows personal-owner closeout for a future reviewed launcher.

Embed the exact output of powershell_source() in a fresh personal PowerShell
process. Loading it twice in one shell is refused. Handles transferred into that
shell have meaning only there. The module starts no process and takes no marker
path.

1. Before the approved start, call New-S2SOwnerEvidence with the attempt's unique
   primary prefix, absolute stage and inclusive cutoffs (Stopwatch seconds), and
   a separately approved recovery prefix. Inside Invoke-S2SOwnerCloseout's Work
   block, use Files.WriteControl(path, bytes, end) only for a control file the
   current launcher consumes. It supports *_preflight.json, owner_admitted.json
   and owner_stop.json on a unique approved attempt path. Terminal acceptance
   requires no historical ticket filename. The current launcher owns its true
   token, control schema, identity and independent consumer checks.
   Use RawStderr.Prepare(info, path, stageEnd, inclusiveEnd) before starting
   the supervisor. Immediately Attach the directly returned Process. Capture starts
   before the separate birth-time query. A birth failure leaves the bytes
   unverified. PollSupervisorExit is the only supervisor exit observation in the
   launcher's poll, with ThrowIfFault for any worker fault. Never call the direct
   Process.HasExited, ExitCode, WaitForExit or another Win32 wait as an earlier
   observer. Before registration the raw owner seals that first signal. After
   registration all Handles exit/live checks of the same supervisor share its
   locked pipe poll, in ordinary and emergency modes. The raw watcher runs
   independently of disk writing. Set-S2SOwnerStage takes a verified phase end.
2. At the existing authenticated claim, construct Handles(uuid, claimSha256).
   WitnessStarted the directly started supervisor, using the registered PID, birth
   FILETIME and pinned full executable. Call Register-S2SOwnerSupervisor with that
   slot while still live. At the owner_worker handoff, Witness its transferred
   duplicate before releasing the private worker gate. At each generation_N handoff,
   Witness that specific Aspen duplicate before letting that generation pass its
   live gate. Use the authenticated event's PID, birth, claim and the pinned full
   image. A future launcher must arrange/live-acknowledge these handoffs or keep
   the outcome uncertain. A failed pre-registration attempt has authority only
   over its own directly started supervisor, and only with positive live proof.
   Never reconstruct a historical handle number or infer an exit from a witness.
3. Keep the host's separate job identity, registered private-child membership
   where applicable, job accounting, worker-return, census, marker identity and
   verified scientific result checks. A census or historical subprocess's private
   job must actually reach zero before its original deadline. Preserve job_fault,
   its last observed count and the earliest alarm. None of those observations
   authenticates a different process. A destructive Stop requires the fresh
   event plus independently rechecked live identity. A naturally signalled
   original handle can yield its actual exit even during a stop race.
4. Supply every authenticated earlier alarm to Set-S2SOwnerEarlierFault immediately.
   It shortens the raw watcher, disk workers and nested metadata writes. Registered
   exit seals with one nonblocking final pipe poll. Before registration, only the
   window ending at the minimum of first observed exit +25 ms, the stage end and
   applicable emergency cap can witness EOF. Later recovery never renews it.
   RawStderr keeps a file handle excluding writes and deletion. It reopens the name
   to verify physical identity, size and SHA-256 before acceptance.
5. For the ordinary route, call Confirm-S2SOwnerEvidence(state, expectedSlots,
   supervisorSlot, cutoff, workerSlot) after the existing host proofs. Supply
   distinct supervisor and worker slots and the entire registered set. An earlier fault or
   reserved exit prevents ordinary acceptance. For the verified emergency route,
   Confirm-S2SEmergencyEvidence additionally takes the worker slot, authenticated
   alarm and host_finish data, and original report cutoff. It requires the first
   failure, matching claim and true registered exits, including the actual
   supervisor disposition 27 or 28 and purpose_met false. The existing +110,
   +120, +240 and +250 second cutoffs remain clipped to the inclusive bound.
6. Files.WriteNew prepares a .preliminary file. Confirmation seals all witnessed
   entries and their actual exits in an immutable native TerminalProof. Later
   handoffs, registry substitution and uncertainty disqualify it. Projected exit
   and process dictionaries are defensive copies. The guard accepts only its own
   proof and checks the current stage, first fault, inclusive limit and held raw
   file. Pass an optional fifth Publish callback to Invoke-S2SOwnerCloseout.
   It receives PublicationGuard, after checked disposal of process duplicates
   and closure of the raw workers, with a duplicate still guarding the original
   physical raw file against writing/deletion. In the callback, WriteReceipt
   the reviewed owner_exit.json then publication_observation.json. Call
   BeforeMarkerDecision, validate the retained marker identity and digest and
   perform the launcher's matching-marker decision under that guard. Recheck
   Check() immediately before the action and use CurrentCutoff. WriteReceipt
   owner_cleanup.json. The guard verifies completion under its current cutoff
   and releases custody. Each canonical receipt is atomically renamed through
   its original exclusive pending-file handle, then independently reopened. The
   original denies foreign writing and deletion through marker and final checks.
   Independent native readers request FileShare.ReadWrite | FileShare.Delete.
   The host owns its true token and independent closed observation. This component
   takes no token pathname. The fifth callback is the only terminal writer. Its
   capability expires on return or error. State.Release is an immutable result
   with mode, cutoff, observed time, proof and published. Without a callback the
   result has published false and carries no publication authority.
7. Set State.Operation before each fallible operation. Supply independent
   potentially failing emergency actions through Invoke-S2SOwnerRecoveryStep.
   The first error, source, native/inner error and clock are captured before
   fallible cleanup. Individual errors are written to independent destinations
   without waiting for the other. A healthy destination can record the other's
   observed failure. Native diagnostic workers retain ordinary, failed-preparation
   and journal disk faults. Each native observation is dispatched immediately,
   even during Work, under the preassigned owner-error ID. Pending classification
   stays explicit until the captured primary links the selected fault. Sidecars
   include managed type and message, native details, the raw capture known then,
   and counts for omitted text and graph edges. Their sinks record both
   intended targets and unknown peer delivery until independently witnessed.
   Named process and error files supplement the aggregate if more facts
   arrive later. The in-memory ledger retains undelivered events. No write or
   deletion of a claimed study or marker is part of failure recovery.

The owner bounds its observations and refuses late success. Windows scheduling,
filesystem calls already in flight, disposal, and arbitrary launcher callbacks
have no guaranteed return time. A late in-flight write may leave orphaned
preliminary evidence. Review the final launcher's callbacks and acceptance gate.
"""

_KERNEL = r"""
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.ExceptionServices;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;

namespace S2SOwnerCloseout {
public sealed class OwnerTimeoutException : TimeoutException {
    public readonly double Cutoff;
    internal OwnerTimeoutException(double cutoff, string operation) : base(operation + " at " + cutoff.ToString("R", CultureInfo.InvariantCulture)) {
        Cutoff = cutoff;
    }
}
public static class Clock {
    public static double Now { get { return (double)Stopwatch.GetTimestamp() / Stopwatch.Frequency; } }
    internal static void Finite(double n) {
        if (Double.IsNaN(n) || Double.IsInfinity(n)) throw new ArgumentException("A finite cutoff is required.");
    }
    public static void Before(double end) {
        Finite(end);
        if (Now >= end) throw new OwnerTimeoutException(end, "Owner deadline expired");
    }
    internal static int Milliseconds(double end) {
        return (int)Math.Max(0, Math.Min(100, Math.Floor((end - Now) * 1000)));
    }
    public static double[] Emergency(double stageEnd, double inclusiveEnd, double observed, double earlier) {
        Finite(stageEnd); Finite(inclusiveEnd); Finite(observed); Finite(earlier);
        double origin = Math.Min(Math.Min(earlier, observed), stageEnd);
        // Frozen first-E1 owner: generations +110, children +120, census +240, publication +250.
        return new double[] {Math.Min(inclusiveEnd, origin + 110), Math.Min(inclusiveEnd, origin + 120),
                             Math.Min(inclusiveEnd, origin + 240), Math.Min(inclusiveEnd, origin + 250)};
    }
}

// Capture close/flush faults without replacing the exception already in flight.
public sealed class Companion {
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<Exception,List<Companion>> Table=
        new System.Runtime.CompilerServices.ConditionalWeakTable<Exception,List<Companion>>();
    public static Companion[] For(Exception error) {
        List<Companion> list;
        if(!Table.TryGetValue(error,out list)) return new Companion[0];
        lock(list) return list.ToArray();
    }
    public readonly string Role, Operation, Utc;
    public readonly double Monotonic;
    public readonly Exception Error;
    private Companion(string role, string operation, Exception error) {
        Monotonic = Clock.Now; Utc = DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture);
        Role = role; Operation = operation; Error = error;
    }
    internal static void Keep(Exception primary, string role, string operation, Exception error) {
        var list=Table.GetOrCreateValue(primary);
        lock(list) list.Add(new Companion(role,operation,error));
    }
    internal static void WithClose(Action action, string role, string operation, Action close, DiskWork work=null, string primaryOperation=null) {
        Exception primary = null;
        try { action(); }
        catch (Exception error) {
            primary=error;
            if (work!=null) work.Remember(primaryOperation ?? operation,error);
            throw;
        }
        finally {
            try { close(); }
            catch (Exception error) {
                if (primary!=null) Keep(primary,role,operation,error);
                if (work!=null) work.Remember(operation,error);
                if (primary==null) throw;
            }
        }
    }
}

internal static class Win {
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    internal static extern SafeFileHandle CreateFileW(string path,uint access,uint share,IntPtr sa,uint creation,uint flags,IntPtr template);
    [DllImport("kernel32.dll",SetLastError=true)]
    internal static extern bool SetFileInformationByHandle(SafeHandle handle,int kind,IntPtr info,uint size);
    [StructLayout(LayoutKind.Sequential)] internal struct FileId { internal ulong Volume, Low, High; }
    [DllImport("kernel32.dll",SetLastError=true)] internal static extern bool GetFileInformationByHandleEx(SafeHandle h,int kind,out FileId id,uint length);
    [DllImport("kernelbase.dll",SetLastError=true)] internal static extern bool CompareObjectHandles(IntPtr first,IntPtr second);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool DuplicateHandle(IntPtr from, SafeHandle handle, IntPtr to, out IntPtr copy, uint access, bool inherit, uint options);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern uint GetProcessId(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool GetProcessTimes(IntPtr handle, out long creation, out long exit, out long kernel, out long user);
    [DllImport("kernel32.dll", EntryPoint="GetProcessTimes", SetLastError=true)] internal static extern bool GetRetainedTimes(SafeHandle handle, out long creation, out long exit, out long kernel, out long user);
    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] internal static extern bool QueryFullProcessImageNameW(IntPtr handle, uint flags, StringBuilder name, ref int size);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern uint WaitForSingleObject(IntPtr handle, uint ms);
    [DllImport("kernel32.dll", EntryPoint="WaitForSingleObject", SetLastError=true)] internal static extern uint WaitRetained(SafeHandle handle, uint ms);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool GetExitCodeProcess(IntPtr handle, out uint code);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool TerminateProcess(IntPtr handle, uint code);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern IntPtr OpenThread(uint access, bool inherit, uint tid);
    [DllImport("kernel32.dll")] internal static extern uint GetCurrentThreadId();
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool CancelSynchronousIo(IntPtr thread);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool PeekNamedPipe(SafeHandle pipe, IntPtr b, uint n, IntPtr read, out uint available, IntPtr left);
    [DllImport("kernel32.dll", SetLastError=true)] internal static extern bool ReadFile(SafeHandle pipe, byte[] data, uint n, out uint read, IntPtr overlapped);
}

internal interface IProcessApi {
    uint Pid(IntPtr h);
    long Birth(IntPtr h);
    string Image(IntPtr h);
    bool Ended(IntPtr h);
    uint Code(IntPtr h);
    IntPtr OpenForObservation(uint pid);
    void Terminate(IntPtr h, uint code);
    void Close(IntPtr h);
}
internal sealed class ProcessApi : IProcessApi {
    public uint Pid(IntPtr h) {
        uint result = Win.GetProcessId(h);
        if (result == 0) throw new Win32Exception();
        return result;
    }
    public long Birth(IntPtr h) {
        long birth, exit, kernel, user;
        if (!Win.GetProcessTimes(h, out birth, out exit, out kernel, out user)) throw new Win32Exception();
        return birth;
    }
    public string Image(IntPtr h) {
        var text = new StringBuilder(32768);
        int size = text.Capacity;
        if (!Win.QueryFullProcessImageNameW(h, 0, text, ref size)) throw new Win32Exception();
        return text.ToString();
    }
    public bool Ended(IntPtr h) {
        uint state = Win.WaitForSingleObject(h, 0);
        if (state == 0) return true;
        if (state == 258) return false;
        if (state == UInt32.MaxValue) throw new Win32Exception();
        throw new InvalidOperationException("Unexpected process wait result: " + state);
    }
    public uint Code(IntPtr h) {
        uint code;
        if (!Win.GetExitCodeProcess(h, out code)) throw new Win32Exception();
        return code;
    }
    public IntPtr OpenForObservation(uint pid) {
        // SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION. This handle cannot terminate.
        IntPtr h = Win.OpenProcess(0x00101000, false, pid);
        if (h == IntPtr.Zero) throw new Win32Exception();
        return h;
    }
    public void Terminate(IntPtr h, uint code) {
        if (!Win.TerminateProcess(h, code)) throw new Win32Exception();
    }
    public void Close(IntPtr h) {
        if (!Win.CloseHandle(h)) throw new Win32Exception();
    }
}
public sealed class ProcessReceipt {
    public readonly string Slot, RegistrationUuid, ClaimSha256, ExpectedImage, ObservedImage;
    public readonly uint Pid, ActualExit;
    public readonly long BirthFileTime, WitnessedHandle;
    public readonly double LiveWitness, ExitObservation;
    internal ProcessReceipt(string slot, string uuid, string digest, string expectedImage, string observedImage,
                            uint pid, long birth, IntPtr handle, uint code, double live, double exit) {
        Slot = slot; RegistrationUuid = uuid; ClaimSha256 = digest;
        ExpectedImage = expectedImage; ObservedImage = observedImage;
        Pid = pid; BirthFileTime = birth; WitnessedHandle = handle.ToInt64(); ActualExit = code;
        LiveWitness = live; ExitObservation = exit;
    }
}
public sealed class Handles : IDisposable {
    private sealed class Entry {
        internal IntPtr Handle;
        internal uint Pid;
        internal long Birth;
        internal string Image, ObservedImage;
        internal double Witnessed;
    }
    private readonly string registration, digest;
    private readonly IProcessApi native;
    private readonly Dictionary<string, Entry> entries = new Dictionary<string, Entry>(StringComparer.Ordinal);
    private readonly Dictionary<string, ProcessReceipt> observations = new Dictionary<string, ProcessReceipt>(StringComparer.Ordinal);
    public ProcessReceipt[] Observed {
        get {
            var copy = new ProcessReceipt[observations.Count];
            observations.Values.CopyTo(copy, 0);
            return copy;
        }
    }
    public sealed class WitnessRecord {
        public string Slot, RegistrationUuid, ClaimSha256, ExpectedImage, ObservedImage, Status;
        public uint Pid; public long BirthFileTime, WitnessedHandle;
        public double LiveWitness; public double? ExitObservation; public uint? ActualExit;
    }
    public WitnessRecord[] Witnesses {
        get {
            var result = new List<WitnessRecord>();
            foreach (var pair in entries) {
                var e=pair.Value;
                var r=new WitnessRecord {Slot=pair.Key, RegistrationUuid=registration, ClaimSha256=digest,
                    ExpectedImage=e.Image, ObservedImage=e.ObservedImage, Pid=e.Pid, BirthFileTime=e.Birth,
                    WitnessedHandle=e.Handle.ToInt64(), LiveWitness=e.Witnessed, Status="witnessed_live"};
                ProcessReceipt exit;
                if (observations.TryGetValue(pair.Key,out exit)) {
                    r.ActualExit=exit.ActualExit; r.ExitObservation=exit.ExitObservation; r.Status="exit_observed";
                }
                result.Add(r);
            }
            return result.ToArray();
        }
    }
    internal void BindSupervisor(string slot, IntPtr direct, uint pid, long birth, bool live, double end) {
        var e=Lookup(slot);
        Clock.Before(end);
        if (pid!=e.Pid || birth!=e.Birth || !Win.CompareObjectHandles(direct,e.Handle))
            throw new InvalidDataException("Direct stderr source and registered supervisor handle differ.");
        Bind(direct,e);
        if (live) Live(direct,e);
        Clock.Before(end);
    }
    private bool disposed, uncertain, terminal;
    private RawStderr supervisorRaw;
    internal void Follow(RawStderr raw) { supervisorRaw=raw; }
    internal void Seal() { if(terminal || disposed || uncertain) throw new InvalidDataException("Registry cannot be sealed."); terminal=true; }
    internal bool SealedHealthy { get { return terminal && !uncertain; } }
    internal bool Closed { get { return disposed; } }
    private bool Ended(IntPtr h) {
        var raw=supervisorRaw ?? (OwnerBudget.Current==null ? null : OwnerBudget.Current.Capture);
        return raw!=null && raw.Owns(h) ? raw.PollSupervisorExit() : native.Ended(h);
    }
    public bool Uncertain { get { return uncertain; } }
    public Handles(string registration, string digest) : this(registration, digest, new ProcessApi()) {}
    internal Handles(string registration, string digest, IProcessApi native) {
        Guid id;
        if (!Guid.TryParseExact(registration, "D", out id) || id == Guid.Empty ||
            digest == null || !System.Text.RegularExpressions.Regex.IsMatch(digest, @"\A[0-9a-f]{64}\z"))
            throw new ArgumentException("An authenticated registration UUID and claim SHA-256 are required.");
        this.registration = registration;
        this.digest = digest;
        this.native = native;
        if(OwnerBudget.Current!=null) OwnerBudget.Current.Admit(this,false);
    }
    private void Registered(string uuid, string hash) {
        if (disposed) throw new ObjectDisposedException("Handles");
        if (uuid != registration || hash != digest) throw new InvalidDataException("Foreign registration.");
    }
    public void CheckClaim(string uuid,string hash) { Registered(uuid,hash); }
    private void Bind(IntPtr h, Entry e) {
        if (native.Pid(h) != e.Pid || native.Birth(h) != e.Birth)
            throw new InvalidDataException("Retained PID or FILETIME differs.");
    }
    private string Live(IntPtr h, Entry e) {
        Bind(h, e); // Establish that this is a process handle before any wait.
        if (Ended(h)) throw new InvalidOperationException("Live process identity was not witnessed.");
        string actual = native.Image(h);
        if (!String.Equals(actual, e.Image, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Live executable path differs.");
        if (Ended(h)) throw new InvalidOperationException("The process exited during the live handoff.");
        return actual;
    }
    public void Witness(string slot, string uuid, string hash, long handle, uint pid, long birth, string image, double end) {
        try {
            Clock.Before(end);
            Registered(uuid, hash);
            if (terminal || String.IsNullOrWhiteSpace(slot) || entries.ContainsKey(slot) || handle <= 0 || pid == 0 ||
                birth <= 0 || String.IsNullOrEmpty(image) || !Path.IsPathRooted(image) || Path.GetFullPath(image) != image)
                throw new InvalidDataException("Incomplete or conflicting live handoff.");
            var e = new Entry {Handle = new IntPtr(handle), Pid = pid, Birth = birth, Image = image};
            foreach (var prior in entries.Values)
                if (prior.Handle == e.Handle || (prior.Pid == pid && prior.Birth == birth))
                    throw new InvalidDataException("Duplicate process or handle registration.");
            e.ObservedImage = Live(e.Handle, e);
            e.Witnessed = Clock.Now;
            // From this point dispose owns this exact authenticated duplicate, even on a late sample.
            entries.Add(slot, e);
            Clock.Before(end);
        } catch { uncertain = true; throw; }
    }
    public long WitnessStarted(string slot, string uuid, string hash, Process process, uint pid, long birth, string image, double end) {
        IntPtr copy = IntPtr.Zero;
        bool copied = false;
        try {
            Clock.Before(end);
            Registered(uuid, hash);
            var self = new IntPtr(-1);
            if (!Win.DuplicateHandle(self, process.SafeHandle, self, out copy, 0, false, 2)) throw new Win32Exception();
            copied = true;
            Witness(slot, uuid, hash, copy.ToInt64(), pid, birth, image, end);
            return copy.ToInt64();
        } catch (Exception first) {
            uncertain = true;
            Entry adopted;
            if (copied && (slot == null || !entries.TryGetValue(slot, out adopted) || adopted.Handle != copy)) {
                try { native.Close(copy); }
                catch (Exception error) { Companion.Keep(first, "fallback", "close locally created supervisor duplicate", error); }
            }
            throw;
        }
    }
    private Entry Lookup(string slot) {
        if (disposed) throw new ObjectDisposedException("Handles");
        return entries[slot];
    }
    private ProcessReceipt ObserveExit(string slot, double end) {
        Clock.Before(end);
        var e = Lookup(slot);
        if (!Ended(e.Handle)) throw new InvalidOperationException("The retained process has not signalled.");
        Bind(e.Handle, e);
        uint code = native.Code(e.Handle);
        double sample = Clock.Now;
        Clock.Before(end);
        ProcessReceipt receipt;
        if (!observations.TryGetValue(slot, out receipt)) {
            receipt = new ProcessReceipt(slot, registration, digest, e.Image, e.ObservedImage, e.Pid, e.Birth, e.Handle, code, e.Witnessed, sample);
            observations.Add(slot, receipt);
        } else if (receipt.ActualExit != code) {
            uncertain = true;
            throw new InvalidDataException("Conflicting exits for the same witnessed duplicate.");
        }
        return receipt;
    }
    public void ObserveAvailable(double end) {
        if(disposed) return;
        foreach(var pair in entries) { Clock.Before(end); if(!observations.ContainsKey(pair.Key) && Ended(pair.Value.Handle)) ObserveExit(pair.Key,end); }
    }
    public uint Exit(string slot, double end) {
        try {return ObserveExit(slot,end).ActualExit;} catch {if(terminal && !disposed) uncertain=true; throw;}
    }
    public Dictionary<string, ProcessReceipt> Exits(string[] slots, double end) {
        if (uncertain || disposed || slots == null || slots.Length == 0 || slots.Length != entries.Count)
            throw new InvalidDataException("Incomplete registered process evidence.");
        var result = new Dictionary<string, ProcessReceipt>(StringComparer.Ordinal);
        foreach (var slot in slots) result.Add(slot, ObserveExit(slot, end));
        Clock.Before(end);
        return result;
    }
    public void Stop(string slot, string uuid, string hash, long handle, uint pid, long birth, string image, uint code, double end) {
        Clock.Before(end);
        Registered(uuid, hash);
        if(terminal){uncertain=true;throw new InvalidDataException("The terminal registry cannot authorize a new stop.");}
        var e = Lookup(slot);
        if (e.Handle.ToInt64() != handle || e.Pid != pid || e.Birth != birth ||
            !String.Equals(e.Image, image, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Newly verified stop event differs from the live handoff.");
        if (Ended(e.Handle)) { ObserveExit(slot,end); return; }
        IntPtr independent=IntPtr.Zero;
        Companion.WithClose(delegate {
            try {
                independent=native.OpenForObservation(pid);
                Live(independent,e);
                Live(e.Handle,e);
                Clock.Before(end);
                if (Ended(e.Handle)) { ObserveExit(slot,end); return; }
                native.Terminate(e.Handle,code);
            } catch (InvalidDataException) { throw; } // A positive identity conflict is never a successful stop.
              catch (OwnerTimeoutException) { throw; }
              catch (Exception) {
                if (!Ended(e.Handle)) throw;
                ObserveExit(slot,end); // Exited during Open, Image or Terminate. Check the original object.
            }
        }, "fallback", "close independent stop observation for " + slot,
           delegate { if (independent!=IntPtr.Zero) native.Close(independent); });
        Clock.Before(end);
    }
    public void Dispose() {
        if (disposed) return;
        disposed = true;
        Exception first = null;
        foreach (var pair in entries) {
            try { native.Close(pair.Value.Handle); }
            catch (Exception error) {
                uncertain = true;
                if (first == null) first = error;
                else Companion.Keep(first, "fallback", "close duplicate for " + pair.Key, error);
            }
        }
        if (first != null) ExceptionDispatchInfo.Capture(first).Throw();
    }
}

// A dedicated thread owns blocking file operations. The owner never joins it
// without an absolute cutoff. Cancellation targets only that thread's pending
// synchronous I/O. A late OS completion cannot become a successful observation.
public sealed class ExceptionWalk {
    public readonly List<Exception> Nodes=new List<Exception>();
    public int SkippedEdges;
    public ExceptionWalk(Exception root) {
        if(root==null) return;
        var seen=new HashSet<Exception>(); var queue=new Queue<Exception>(); queue.Enqueue(root); seen.Add(root);
        while(queue.Count!=0) {
            var e=queue.Dequeue(); Nodes.Add(e);
            var aggregate=e as AggregateException;
            if(aggregate!=null) {
                var children=aggregate.InnerExceptions;
                int i=0;
                for(;i<children.Count && seen.Count<256;i++) Add(children[i],seen,queue);
                SkippedEdges+=children.Count-i;
            }
            else Add(e.InnerException,seen,queue);
        }
    }
    private void Add(Exception next,HashSet<Exception> seen,Queue<Exception> queue) {
        if(next==null || seen.Contains(next)) return;
        if(seen.Count>=256) { SkippedEdges++; return; }
        seen.Add(next); queue.Enqueue(next);
    }
    internal static int? Native(Exception e) {
        var win=e as Win32Exception;
        if(win!=null) return win.NativeErrorCode;
        return ((e.HResult & 0x7fff0000)==0x00070000) ? (int?)(e.HResult & 65535) : null;
    }
}
public sealed class OwnerBudget {
    [ThreadStatic] internal static OwnerBudget Current;
    internal Func<string,DiskWork,FileStream> MetadataFactory { get; set; }
    public RawStderr Capture { get; internal set; }
    internal Action AfterGuardValidation=null;
    private OwnerInvocation invocation;
    public OwnerInvocation BeginInvocation() {
        lock(gate) {if(invocation!=null || Current!=this) throw new InvalidOperationException("An owner invocation is single use.");
            invocation=new OwnerInvocation(this); return invocation;}
    }
    public Handles OriginalRegistry {get {return Terminal!=null ? Terminal.Registry : admitted;}}
    private Handles admitted;
    internal void Admit(Handles known,bool authenticated) { if(admitted==null || authenticated) admitted=known; }
    private readonly Dictionary<string,DiskFault> observed=new Dictionary<string,DiskFault>();
    private readonly List<DiskFault> transportFailures=new List<DiskFault>();
    public DiskFault[] TransportFailures { get { lock(gate) return transportFailures.ToArray(); } }
    private string[] destinations=new string[0];
    public readonly string PrimaryId=Guid.NewGuid().ToString("D");
    private string primary,attempt,selectedFault;
    private int retiring;
    internal void StartRetirement(){lock(gate) retiring++;}
    internal void EndRetirement(){lock(gate) retiring--; }
    public DiskFault[] Faults { get { lock(gate) { var result=new List<DiskFault>();
        foreach(var f in observed.Values) if(!f.Diagnostic) result.Add(f); return result.ToArray(); } } }
    public bool Pending { get { lock(gate) return jobs.Count!=0 || retiring!=0; } }
    public void Configure(string id,string main,string recovery) { if(attempt!=null) throw new InvalidOperationException("Observation scope is immutable."); attempt=id;
        destinations=String.IsNullOrWhiteSpace(recovery)||String.Equals(main,recovery,StringComparison.OrdinalIgnoreCase) ? new[]{main} : new[]{main,recovery}; }
    public void ThrowWorkFault() { var all=Faults; if(all.Length!=0) ExceptionDispatchInfo.Capture(all[0].Error).Throw(); }
    public void FinishWork(double cutoff) {
        for(;;) {
            ThrowWorkFault(); Clock.Before(Math.Min(cutoff,Limit));
            lock(gate) if(jobs.Count==0 && retiring==0) break;
            Thread.Sleep(1);
        }
        ThrowWorkFault();
    }
    public void Arm(string primaryId,string originFault) {
        lock(gate) {
            if(primary!=null) return;
            if(primaryId!=PrimaryId) throw new InvalidDataException("The primary identity differs from the observation group.");
            primary=primaryId; selectedFault=String.IsNullOrEmpty(originFault)?null:originFault;
        }
        SendNative(null);
    }
    internal void Record(DiskFault f,string target,bool diagnostic,bool silent) {
        if(silent) {lock(gate) {f.Target=target; f.Diagnostic=true; transportFailures.Add(f);} return;}
        lock(gate) {
            if(observed.ContainsKey(f.Id)) return;
            f.Target=target; f.Diagnostic=diagnostic; observed.Add(f.Id,f);
        }
        // The event is durable if a destination can finish now, even if Work never returns in time.
        if(!diagnostic) Shorten(Math.Min(Limit,Math.Min(Stage,f.Monotonic)+250));
        SendNative(f);
    }
    private static string Quoted(string value) {
        if(value==null) return "null";
        var s=new StringBuilder("\""); foreach(char c in value) {
            if(c=='"' || c=='\\') s.Append('\\').Append(c);
            else if(c<32 || Char.IsSurrogate(c)) s.Append("\\u").Append(((int)c).ToString("x4")); else s.Append(c);
        }
        return s.Append('"').ToString();
    }
    private static string Limited(string text,int units,out int omitted) {
        omitted=0; if(text==null || text.Length<=units) return text;
        if(units>0 && Char.IsHighSurrogate(text[units-1])) units--;
        string keep=text.Substring(0,units); omitted=Encoding.UTF8.GetByteCount(text)-Encoding.UTF8.GetByteCount(keep); return keep;
    }
    private void SendNative(DiskFault f) {
        double end=Limit; if(destinations.Length==0 || Clock.Now>=end) return;
        string known,selected; lock(gate) {known=primary;selected=selectedFault;}
        var codes=new List<string>(); var nodes=new List<string>(); int skipped=0,omittedNotes=0;
        if(f!=null) {
            var walk=new ExceptionWalk(f.Error); skipped=walk.SkippedEdges;
            foreach(var e in walk.Nodes) {
                int? code=ExceptionWalk.Native(e); if(code.HasValue) codes.Add(code.Value.ToString(CultureInfo.InvariantCulture));
                int removed; string msg=Limited(e.Message,nodes.Count<32?384:0,out removed); if(removed>0) omittedNotes++;
                int typeRemoved; string type=Limited(e.GetType().FullName,192,out typeRemoved);
                nodes.Add("{\"type\":"+Quoted(type)+",\"omitted_type_utf8_bytes\":"+typeRemoved+
                    ",\"hresult\":"+e.HResult+",\"native_code\":"+(code.HasValue?code.Value.ToString(CultureInfo.InvariantCulture):"null")+
                    ",\"message\":"+Quoted(msg)+",\"omitted_message_utf8_bytes\":"+removed+"}");
            }
        }
        var targets=new List<string>(); var targetLoss=new List<string>();
        foreach(var d in destinations){int cut; targets.Add(Quoted(Limited(d,1536,out cut)));targetLoss.Add(cut.ToString(CultureInfo.InvariantCulture));}
        int lostPath,lostOp,lostRaw;
        string failed=Limited(f==null?null:f.Target,1536,out lostPath),op=Limited(f==null?"classify original owner fault":f.Operation,384,out lostOp);
        var raw=Capture; var bytesSeal=raw==null?null:raw.ObservedBytes;
        string rawPath=Limited(raw==null?null:raw.Path,1536,out lostRaw);
        string text="{\"attempt\":"+Quoted(attempt)+",\"primary_id\":"+Quoted(PrimaryId)+",\"primary_classification\":"+
            Quoted(known==null?"pending_classification":"captured")+",\"selected_fault_id\":"+Quoted(selected)+",\"fault_id\":"+Quoted(f==null?null:f.Id)+
            ",\"hresult\":"+(f==null?"null":f.Error.HResult.ToString(CultureInfo.InvariantCulture))+",\"destinations\":["+String.Join(",",targets.ToArray())+
            "],\"omitted_destination_utf8_bytes\":["+String.Join(",",targetLoss.ToArray())+
            "],\"peer_delivery\":\"unknown unless independently witnessed\",\"failed_target\":"+Quoted(failed)+",\"omitted_target_utf8_bytes\":"+lostPath+
            ",\"operation\":"+Quoted(op)+",\"omitted_operation_utf8_bytes\":"+lostOp+",\"native_codes\":["+String.Join(",",codes.ToArray())+
            "],\"exceptions\":["+String.Join(",",nodes.ToArray())+"],\"visited_nodes\":"+nodes.Count+",\"skipped_child_edges\":"+skipped+
            ",\"unvisited_descendants_unknown\":"+(skipped==0?"false":"true")+",\"shortened_messages\":"+omittedNotes+
            ",\"terminal_disposition\":\"uncertain\",\"process_evidence\":\"requires separate registered process ledger\",\"stderr\":{\"path\":"+Quoted(rawPath)+",\"omitted_path_utf8_bytes\":"+lostRaw+",\"status\":"+
            Quoted(bytesSeal==null?"no_complete_raw_receipt_at_observation":"bytes_sealed_terminal_disposition_unconfirmed")+
            ",\"bytes\":"+(bytesSeal==null?"null":bytesSeal.Bytes.ToString(CultureInfo.InvariantCulture))+",\"sha256\":"+Quoted(bytesSeal==null?null:bytesSeal.Sha256)+
            ",\"file_identity\":"+Quoted(bytesSeal==null?null:bytesSeal.FileIdentity)+",\"source_pid\":"+(bytesSeal==null?"null":bytesSeal.SourcePid.ToString(CultureInfo.InvariantCulture))+
            ",\"source_birth\":"+(bytesSeal==null?"null":bytesSeal.SourceBirth.ToString(CultureInfo.InvariantCulture))+
            ",\"exit_observed\":"+(bytesSeal==null?"null":bytesSeal.ExitObservation.ToString("R",CultureInfo.InvariantCulture))+
            ",\"eof_observed\":"+(bytesSeal==null?"null":bytesSeal.EofObservation.ToString("R",CultureInfo.InvariantCulture))+"}"+
            ",\"monotonic\":"+(f==null?Clock.Now:f.Monotonic).ToString("R",CultureInfo.InvariantCulture)+",\"utc\":"+Quoted(f==null?DateTime.UtcNow.ToString("o"):f.Utc)+"}\n";
        byte[] bytes=Encoding.UTF8.GetBytes(text); string suffix=f==null?".sinks."+attempt:".native."+f.Id;
        var previous=Enter(this); // Resource-release threads and delayed callers use this same tracked budget.
        try {
            foreach(var dest in destinations) {
                string path=dest+suffix+".json";
                try {Files.BeginNative(path,bytes,end);} catch(Exception error){Record(DiskFault.Capture("start independent diagnostic",error),path,true,true);}
            }
        } finally {Enter(previous);}
    }
    public TerminalProof Terminal { get; private set; }
    internal double Limit { get { lock(gate) return end; } }
    public double Stage { get; private set; }
    public double? FirstFault { get; private set; }
    public void Earlier(double value) { Clock.Finite(value); if(!FirstFault.HasValue || value<FirstFault.Value) FirstFault=value; }
    public void SetStage(double value) { Clock.Finite(value); Stage=Terminal==null ? value : Math.Min(Stage,value); }
    public void Confirm(Handles registered, RawStderr raw, string[] slots, string supervisor, string worker, string mode,
                        double cut, double fault, double report, RawReceipt bytes, FileReceipt file) {
        if(Terminal!=null || supervisor==worker || String.IsNullOrEmpty(worker)) throw new InvalidDataException("Distinct terminal roles and one confirmation are required.");
        if(Capture!=raw) throw new InvalidDataException("Captured raw owner changed.");
        var exits=registered.Exits(slots,cut);
        if(!exits.ContainsKey(supervisor) || !exits.ContainsKey(worker)) throw new InvalidDataException("Both terminal roles are required.");
        if(mode=="ordinary" && exits[supervisor].ActualExit!=exits[worker].ActualExit) throw new InvalidDataException("Ordinary supervisor and worker exits differ.");
        var proof=new TerminalProof(registered,raw,exits,supervisor,worker,mode,cut,fault,report,bytes,file);
        Clock.Before(cut); registered.Seal(); Terminal=proof;
    }
    private readonly object gate=new object();
    private readonly HashSet<DiskWork> jobs=new HashSet<DiskWork>();
    private double end;
    public OwnerBudget(double end) { Clock.Before(end); this.end=end; Stage=end; }
    public static OwnerBudget Enter(OwnerBudget next) { var old=Current; Current=next; return old; }
    internal double Add(DiskWork job) { lock (gate) { jobs.Add(job); return end; } }
    internal void Remove(DiskWork job) { lock (gate) jobs.Remove(job); }
    public void Shorten(double limit) {
        Clock.Finite(limit);
        DiskWork[] snapshot;
        lock (gate) { end=Math.Min(end,limit); snapshot=new DiskWork[jobs.Count]; jobs.CopyTo(snapshot); limit=end; }
        foreach (var job in snapshot) job.Shorten(limit);
    }
}
public sealed class DiskFault {
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<Exception,DiskFault> LookupTable=
        new System.Runtime.CompilerServices.ConditionalWeakTable<Exception,DiskFault>();
    internal static DiskFault Capture(string op,Exception error) {
        return LookupTable.GetValue(error,delegate(Exception e) { return new DiskFault(op,e); });
    }
    public static DiskFault For(Exception error) { DiskFault fact; return LookupTable.TryGetValue(error,out fact) ? fact : null; }
    public readonly string Id, Operation, Utc;
    public string Target { get; internal set; }
    public bool Diagnostic { get; internal set; }
    public readonly double Monotonic;
    public readonly Exception Error;
    internal DiskFault(string op,Exception error) {
        Id=Guid.NewGuid().ToString("D"); Operation=op; Error=error;
        Monotonic=Clock.Now; Utc=DateTime.UtcNow.ToString("o",CultureInfo.InvariantCulture);
    }
}
public sealed class DiskWork {
    private readonly object gate = new object();
    private readonly ManualResetEventSlim done = new ManualResetEventSlim(false);
    private double limit;
    private volatile bool cancelled;
    private Exception failure;
    private IntPtr threadHandle;
    private readonly List<DiskFault> faults=new List<DiskFault>();
    private readonly OwnerBudget parent;
    private readonly string target;
    private readonly bool journal, silent;
    public DiskFault[] Faults { get { lock(gate) return faults.ToArray(); } }
    public bool Done { get { return done.IsSet; } }
    internal void Retire() { done.Wait(); } // Only a background resource releaser may call this.
    internal double Limit { get { return Volatile.Read(ref limit); } }
    public FileReceipt Publication { get; internal set; }
    internal void Remember(string operation,Exception error) {
        DiskFault fact;
        lock (gate) {
            foreach (var existing in faults) if (Object.ReferenceEquals(existing.Error,error)) return;
            if (failure==null) failure=error;
            fact=DiskFault.Capture(operation,error); faults.Add(fact);
        }
        if(parent!=null) parent.Record(fact,target,journal,silent);
    }
    public void ThrowIfFault() {
        Exception first;
        lock (gate) first=failure;
        if (first!=null) ExceptionDispatchInfo.Capture(first).Throw();
    }
    internal DiskWork(double end, Action<DiskWork> work, string target=null, bool journal=false, bool silent=false) {
        this.target=target; this.journal=journal; this.silent=silent;
        Clock.Before(end);
        limit=end;
        parent=OwnerBudget.Current;
        if(parent!=null) {
            Shorten(parent.Add(this));
            try { Clock.Before(limit); } catch { parent.Remove(this); throw; }
        }
        var thread = new Thread(delegate() {
            var previous=OwnerBudget.Enter(parent);
            try {
                lock (gate) {
                    threadHandle = Win.OpenThread(0x0001, false, Win.GetCurrentThreadId()); // THREAD_TERMINATE for CancelSynchronousIo
                    if (threadHandle == IntPtr.Zero) throw new Win32Exception();
                }
                Check();
                work(this);
                Check();
            } catch (Exception error) { Remember("disk operation",error); }
            finally {
                lock (gate) {
                    if (threadHandle != IntPtr.Zero && !Win.CloseHandle(threadHandle)) {
                        var error = new Win32Exception();
                        if(failure!=null) Companion.Keep(failure,"file","release disk worker handle",error);
                        Remember("release disk worker handle",error);
                    }
                    threadHandle = IntPtr.Zero;
                }
                if (parent!=null) parent.Remove(this);
                OwnerBudget.Enter(previous);
                done.Set();
            }
        });
        thread.IsBackground = true;
        try { thread.Start(); }
        catch { if(parent!=null) parent.Remove(this); done.Set(); throw; }
    }
    internal void Check() {
        if (cancelled) throw new OperationCanceledException("Owner evidence I/O cancelled.");
        Clock.Before(Volatile.Read(ref limit));
    }
    public void Shorten(double end) {
        Clock.Finite(end);
        lock (gate) { Volatile.Write(ref limit, Math.Min(limit, end)); }
        if (Clock.Now >= end) Cancel();
    }
    public void Cancel() {
        lock (gate) {
            cancelled = true;
            if (threadHandle != IntPtr.Zero) Win.CancelSynchronousIo(threadHandle);
        }
    }
    internal void Observe(ManualResetEventSlim ready, double end) {
        Clock.Finite(end);
        end = Math.Min(end, Volatile.Read(ref limit));
        while (Clock.Now < (end=Math.Min(end,Volatile.Read(ref limit)))) {
            ThrowIfFault();
            if (done.IsSet) {
                ThrowIfFault();
                Clock.Before(end);
                return;
            }
            if (ready != null && ready.IsSet) { Clock.Before(end); return; }
            // The start latch and done may race on open failure. Poll both.
            int ms = Math.Min(10, Clock.Milliseconds(end));
            if (ms > 0) (ready ?? done).Wait(ms); else Thread.Yield();
        }
        Cancel();
        throw new OwnerTimeoutException(end, "Owner evidence I/O was not observed");
    }
    public void Wait(double end) {
        Shorten(end);
        Observe(null, end);
    }
}
public sealed class FileReceipt {
    public readonly string Path, CreatedIdentity, ReopenedIdentity, Sha256;
    public readonly long Bytes;
    public readonly double Observed;
    internal FileReceipt(string path,string created,string reopened,string sha,long bytes) {
        Path=path; CreatedIdentity=created; ReopenedIdentity=reopened; Sha256=sha; Bytes=bytes; Observed=Clock.Now;
    }
}
public static class Files {
    internal const int Block = 16384;
    internal static void CheckPath(string path, DiskWork work) {
        if (String.IsNullOrWhiteSpace(path) || path.Length < 3 || path[1] != ':' || path[2] != '\\' ||
            path.IndexOf(':', 2) >= 0 || !String.Equals(Path.GetFullPath(path), path, StringComparison.Ordinal))
            throw new ArgumentException("An absolute local attempt file is required.");
        for (var parent = Directory.GetParent(path); parent != null; parent = parent.Parent) {
            work.Check();
            if ((File.GetAttributes(parent.FullName) & FileAttributes.ReparsePoint) != 0)
                throw new IOException("A reparse point occurs in the evidence directory.");
        }
    }
    internal static FileStream OpenNew(string path, DiskWork work) {
        CheckPath(path, work);
        work.Check();
        return new FileStream(path, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.Read, 1,
                              FileOptions.SequentialScan | FileOptions.WriteThrough);
    }
    internal static FileStream CreateMetadata(string path,DiskWork work) {
        CheckPath(path,work); work.Check();
        return new FileStream(path,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.Read | FileShare.Delete,1,FileOptions.WriteThrough);
    }
    internal static string Id(SafeHandle handle) {
        Win.FileId id;
        if (!Win.GetFileInformationByHandleEx(handle,18,out id,24)) throw new Win32Exception();
        return id.Volume.ToString("x16")+":"+id.High.ToString("x16")+id.Low.ToString("x16");
    }
    internal static SafeFileHandle Retain(SafeHandle source) {
        var self=new IntPtr(-1); IntPtr copy;
        if (!Win.DuplicateHandle(self,source,self,out copy,0,false,2)) throw new Win32Exception();
        return new SafeFileHandle(copy,true);
    }
    internal static string Hex(byte[] digest) { return BitConverter.ToString(digest).Replace("-","").ToLowerInvariant(); }
    internal static FileReceipt Reopen(string path,string created,long expected,string sha,DiskWork work) {
        CheckPath(path,work); work.Check();
        using (var file=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete,Block))
        using (var hash=SHA256.Create()) {
            string actual=Id(file.SafeFileHandle);
            if (actual!=created || file.Length!=expected) throw new InvalidDataException("Reopened file identity or length differs.");
            var buf=new byte[Block]; int n; long count=0;
            while (true) {
                work.Check(); n=file.Read(buf,0,buf.Length); work.Check();
                if (n==0) break;
                hash.TransformBlock(buf,0,n,null,0); count+=n;
            }
            hash.TransformFinalBlock(new byte[0],0,0);
            if (count!=expected || Hex(hash.Hash)!=sha) throw new InvalidDataException("Reopened file bytes differ.");
            work.Check(); return new FileReceipt(path,created,actual,sha,count);
        }
    }
    public static string PreliminaryName(string path) {
        return path.EndsWith(".preliminary",StringComparison.Ordinal) ? path : path+".preliminary";
    }
    private static bool JournalName(string path) {
        return System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(path),
            @"\.(?:primary|fallback|delivery|file|errors|process|sinks|native)\.[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\.json\z");
    }
    internal static void WriteBlocks(Stream stream, byte[] bytes, DiskWork work) {
        for (int at = 0; at < bytes.Length; ) {
            work.Check();
            int size = Math.Min(Block, bytes.Length - at);
            stream.Write(bytes, at, size);
            work.Check();
            at += size;
        }
    }
    public static DiskWork BeginNew(string path, byte[] bytes, double end) {
        return BeginSelected(path,bytes,end,false);
    }
    public static DiskWork BeginDiagnostic(string path,byte[] bytes,double end) {
        if(!JournalName(path)) throw new ArgumentException("An identified diagnostic journal name is required.");
        return BeginSelected(path,bytes,end,true);
    }
    internal static DiskWork BeginNative(string path,byte[] bytes,double end) { return BeginSelected(path,bytes,end,true,true); }
    private static DiskWork BeginSelected(string path,byte[] bytes,double end,bool diagnostic,bool silent=false) {
        var budget=OwnerBudget.Current;
        return BeginNew(path,bytes,end,budget!=null && budget.MetadataFactory!=null ? budget.MetadataFactory : CreateMetadata,null,diagnostic,silent);
    }
    internal static DiskWork BeginNew(string path, byte[] bytes, double end, Func<string, DiskWork, FileStream> create,
                                      Action<string> beforeReopen=null, bool diagnostic=false,bool silent=false) {
        Clock.Before(end);
        if (bytes == null || bytes.Length > 1048576)
            throw new ArgumentException("A metadata record must be at most 1 MiB. Raw stderr is streamed separately.");
        var owned=(byte[])bytes.Clone();
        if(!diagnostic) path=PreliminaryName(path);
        return new DiskWork(end, delegate(DiskWork work) {
            string sha; using(var hash=SHA256.Create()) sha=Hex(hash.ComputeHash(owned));
            string pending=path+".pending";
            var file=create(pending,work);
            SafeFileHandle retained=null;
            string created=null;
            try {
              Companion.WithClose(delegate {
                created=Id(file.SafeFileHandle); retained=Retain(file.SafeFileHandle);
                WriteBlocks(file, owned, work);
                work.Check();
                file.Flush(true);
                work.Check();
                if (file.Length != owned.Length) throw new IOException("Metadata size differs after flush.");
                work.Check();
              }, "file", "close pending metadata", file.Dispose,work,"write pending metadata");
              work.Check();
              File.Move(pending,path);
              if(beforeReopen!=null) beforeReopen(path);
              work.Check();
              work.Publication=Reopen(path,created,owned.Length,sha,work);
            } finally { if(retained!=null) retained.Dispose(); }
        },path,diagnostic && JournalName(path),silent);
    }
    internal static FileReceipt WriteExact(string path,byte[] bytes,double end) {
        var work=BeginSelected(path,bytes,end,true); work.Wait(end); return work.Publication;
    }
    public static FileReceipt WriteControl(string path,byte[] bytes,double end) {
        string name=Path.GetFileName(path);
        if(name!="owner_admitted.json" && name!="owner_stop.json" && !System.Text.RegularExpressions.Regex.IsMatch(name,@"\A[a-z0-9_]+_preflight\.json\z"))
            throw new ArgumentException("Unknown live control name.");
        return WriteExact(path,bytes,end);
    }
    public static FileReceipt WriteNew(string path, byte[] bytes, double end) {
        var work=BeginNew(path,bytes,end);
        work.Wait(end);
        if (work.Publication==null) throw new IOException("Publication identity was not witnessed.");
        return work.Publication;
    }
}
// Creation, rename, reopen and final checks all overlap the original deny-write/delete handle.
internal sealed class HeldReceipt {
    internal FileReceipt Receipt;
    private readonly string path;
    private readonly object gate=new object();
    private SafeFileHandle hold;
    private bool retired;
    internal HeldReceipt(string path) {this.path=path;}
    private void Adopt(SafeFileHandle original) {
        var duplicate=Files.Retain(original);
        lock(gate) {
            if(!retired){hold=duplicate;return;}
        }
        duplicate.Dispose(); throw new ObjectDisposedException("Receipt custody");
    }
    private static void Rename(SafeFileHandle source,string destination) {
        var name=Encoding.Unicode.GetBytes(destination);
        int lengthOffset=2*IntPtr.Size, nameOffset=lengthOffset+4;
        var bytes=new byte[nameOffset+name.Length+2]; // Zero-terminated UTF-16 buffer; FileNameLength excludes its terminator.
        Array.Copy(BitConverter.GetBytes(name.Length),0,bytes,lengthOffset,4);
        Array.Copy(name,0,bytes,nameOffset,name.Length);
        var info=Marshal.AllocHGlobal(bytes.Length);
        try {
            Marshal.Copy(bytes,0,info,bytes.Length);
            if(!Win.SetFileInformationByHandle(source,3,info,(uint)bytes.Length)) throw new Win32Exception();
        } finally {Marshal.FreeHGlobal(info);}
    }
    internal void Create(byte[] payload,double end) {
        if(payload==null || payload.Length>1048576) throw new InvalidDataException("A final receipt must be at most 1 MiB.");
        var bytes=(byte[])payload.Clone();
        var task=new DiskWork(end,delegate(DiskWork work){
            Files.CheckPath(path,work); work.Check();
            string pending=path+".pending";
            // GENERIC_READ | GENERIC_WRITE | DELETE; only foreign read access is shared.
            using(var native=Win.CreateFileW(pending,0xc0010000,1,IntPtr.Zero,1,0x80000080,IntPtr.Zero)) {
                if(native.IsInvalid) throw new Win32Exception();
                string id=Files.Id(native),sha; work.Check();
                using(var hash=SHA256.Create()) sha=Files.Hex(hash.ComputeHash(bytes));
                using(var writer=new FileStream(native,FileAccess.ReadWrite,1)) {
                    Adopt(writer.SafeFileHandle); Files.WriteBlocks(writer,bytes,work);
                    work.Check(); writer.Flush(true); work.Check();
                    if(writer.Length!=bytes.Length) throw new InvalidDataException("Final receipt size differs after flush.");
                }
                work.Check(); Rename(hold,path); work.Check();
                Receipt=Files.Reopen(path,id,bytes.Length,sha,work);
                work.Check();
            }
        },path);
        task.Wait(end); Clock.Before(end);
    }
    internal void CheckId() {
        if(Receipt==null || hold==null || hold.IsClosed || Files.Id(hold)!=Receipt.CreatedIdentity)
            throw new InvalidDataException("Canonical receipt custody changed.");
    }
    internal void Retire() { lock(gate) {retired=true; if(hold!=null) hold.Dispose();} }
}
public sealed class TerminalProof {
    public readonly string mode, Supervisor, Worker;
    public readonly double cutoff, first_fault, report_limit;
    public readonly RawReceipt stderr;
    public readonly FileReceipt raw_file;
    internal readonly Handles Registry;
    internal readonly RawStderr Capture;
    private readonly Dictionary<string,ProcessReceipt> rows;
    public Dictionary<string,ProcessReceipt> processes { get { return new Dictionary<string,ProcessReceipt>(rows,StringComparer.Ordinal); } }
    public Dictionary<string,uint> exits { get { var result=new Dictionary<string,uint>(StringComparer.Ordinal);
        foreach(var p in rows) result.Add(p.Key,p.Value.ActualExit); return result; } }
    internal TerminalProof(Handles registry,RawStderr capture,Dictionary<string,ProcessReceipt> rows,string supervisor,string worker,
                           string mode,double cut,double fault,double report,RawReceipt bytes,FileReceipt file) {
        Registry=registry; Capture=capture; this.rows=rows; Supervisor=supervisor; Worker=worker;
        this.mode=mode; cutoff=cut; first_fault=fault; report_limit=report; stderr=bytes; raw_file=file;
    }
    public void Check(Handles registry,RawStderr capture) {
        if(!Object.ReferenceEquals(Registry,registry) || !Object.ReferenceEquals(Capture,capture) || !registry.SealedHealthy || registry.Closed)
            throw new InvalidDataException("The sealed terminal registry or custody changed.");
    }
}
public sealed class PublicationResult {
    public readonly TerminalProof proof; public readonly string mode; public readonly double cutoff,observed; public readonly bool published;
    internal PublicationResult(TerminalProof proof,double cut,bool published) {
        this.proof=proof; mode=proof.mode; cutoff=cut; this.published=published; observed=Clock.Now;
    }
}
// Only the active native invocation can create and retire this callback capability.
public sealed class PublicationGuard {
    public readonly TerminalProof proof;
    public readonly string mode;
    public readonly double cutoff;
    private readonly OwnerBudget owner;
    private readonly SafeFileHandle hold;
    private readonly int thread;
    private readonly List<HeldReceipt> records=new List<HeldReceipt>();
    private string directory;
    private int phase;
    private bool active=true;
    internal PublicationGuard(OwnerBudget owner,TerminalProof proof,double end,SafeFileHandle rawHold) {
        if(owner.Terminal!=proof || !proof.Registry.Closed || !proof.Registry.SealedHealthy || !proof.Capture.Retired)
            throw new InvalidDataException("Checked process disposal and raw retirement are required.");
        this.owner=owner; this.proof=proof; mode=proof.mode; cutoff=Math.Min(proof.cutoff,end);
        hold=rawHold; thread=Thread.CurrentThread.ManagedThreadId;
    }
    private double Deadline { get { return Math.Min(Math.Min(cutoff,owner.Limit),mode=="ordinary" ? owner.Stage : cutoff); } }
    public double CurrentCutoff { get {return Deadline;} }
    public void Check() {
        Clock.Before(Deadline);
        if(!active || Thread.CurrentThread.ManagedThreadId!=thread || OwnerBudget.Current!=owner) throw new InvalidOperationException("The publication callback is not active.");
        if((mode=="ordinary" && owner.FirstFault.HasValue) || (mode=="emergency" && (owner.FirstFault!=proof.first_fault || owner.Limit!=proof.report_limit))) throw new InvalidDataException("A new fault displaced the terminal proof.");
        if(hold.IsClosed || !proof.Registry.SealedHealthy || Files.Id(hold)!=proof.stderr.FileIdentity)
            throw new InvalidDataException("The terminal raw file is no longer held.");
        foreach(var record in records) record.CheckId();
        if(owner.AfterGuardValidation!=null) owner.AfterGuardValidation();
        Clock.Before(Deadline);
    }
    private void VerifyFile(FileReceipt record) {
        var verify=new DiskWork(Deadline,delegate(DiskWork work) {
            Files.Reopen(record.Path,record.CreatedIdentity,record.Bytes,record.Sha256,work);
        },record.Path);
        verify.Wait(Deadline); Clock.Before(Deadline);
    }
    private void VerifyAll() {
        owner.FinishWork(Deadline); VerifyFile(proof.raw_file);
        foreach(var r in records) VerifyFile(r.Receipt);
        Check();
    }
    public FileReceipt WriteReceipt(string path,byte[] bytes) {
        Check(); if(phase==0) VerifyAll();
        string expected=phase==0 ? "owner_exit.json" : phase==1 ? "publication_observation.json" : phase==3 ? "owner_cleanup.json" : null;
        if(expected==null || Path.GetFileName(path)!=expected || (directory!=null && Path.GetDirectoryName(path)!=directory))
            throw new InvalidDataException("Unexpected conditional publication name or sequence.");
        directory=Path.GetDirectoryName(path);
        var custody=new HeldReceipt(path); records.Add(custody);
        custody.Create(bytes,Deadline); Check(); phase++; return custody.Receipt;
    }
    public void BeforeMarkerDecision() {
        Check(); if(phase!=2) throw new InvalidOperationException("Both confirmed receipts are required before the marker decision.");
        VerifyAll(); phase=3; Clock.Before(Deadline);
    }
    internal void Complete() {
        Check(); if(phase!=4) throw new InvalidDataException("Publication and marker evidence are incomplete.");
        VerifyAll(); Clock.Before(Deadline);
    }
    internal void Retire() { active=false; foreach(var r in records) r.Retire(); }
}
public sealed class OwnerInvocation {
    private readonly OwnerBudget owner;
    private readonly int thread;
    private int phase;
    public string Operation { get; private set; }
    internal OwnerInvocation(OwnerBudget owner) {this.owner=owner;thread=Thread.CurrentThread.ManagedThreadId;}
    private void Require(int expected) {
        if(phase!=expected || Thread.CurrentThread.ManagedThreadId!=thread || OwnerBudget.Current!=owner)
            throw new InvalidOperationException("Outside the active owner invocation phase.");
    }
    public bool RunWork(Func<bool> work) { Require(0); phase=1; bool ok=work(); phase=ok ? 2 : 4; return ok; }
    public PublicationResult Finish(Handles registry,RawStderr raw,TerminalProof proof,double end,Action<PublicationGuard> publish) {
        Require(2); phase=3;
        if(proof==null || owner.Terminal!=proof) throw new InvalidDataException("The owner's sealed native proof is required.");
        proof.Check(registry,raw);
        double cut=Math.Min(Math.Min(end,proof.cutoff),owner.Limit);
        if(proof.mode=="ordinary") cut=Math.Min(cut,owner.Stage);
        Operation="observe all owner I/O before release"; owner.FinishWork(cut);
        Operation="recheck custody at the release boundary";
        using(var hold=raw.Lease(cut)) {
            Operation="dispose registered duplicates"; registry.Dispose(); Clock.Before(cut);
            Operation="release raw custody and confirm closure"; raw.CloseBefore(cut); Clock.Before(cut);
            var guard=new PublicationGuard(owner,proof,cut,hold);
            try {
                guard.Check();
                if(publish!=null) {
                    Operation="conditional personal publication and marker decision";
                    publish(guard); guard.Complete();
                }
                cut=Math.Min(cut,guard.CurrentCutoff); guard.Check();
            } finally {guard.Retire();}
        }
        phase=4;
        cut=Math.Min(cut,owner.Limit); if(proof.mode=="ordinary") cut=Math.Min(cut,owner.Stage);
        var result=new PublicationResult(proof,cut,publish!=null); Clock.Before(cut); return result;
    }
}
public sealed class RawReceipt {
    public readonly string Path,Sha256,FileIdentity;
    public readonly long Bytes,SourceBirth;
    public readonly uint SourcePid;
    public readonly double ExitObservation,EofObservation;
    internal RawReceipt(string path,string id,long count,string sha,uint pid,long birth,double exit,double eof) {
        Path=path; FileIdentity=id; Bytes=count; Sha256=sha; SourcePid=pid; SourceBirth=birth;
        ExitObservation=exit; EofObservation=eof;
    }
}
public sealed class RawStderr : IDisposable {
    private readonly ManualResetEventSlim opened=new ManualResetEventSlim(false), attached=new ManualResetEventSlim(false),
        identityReady=new ManualResetEventSlim(false), released=new ManualResetEventSlim(false);
    private readonly object readGate=new object(), releaseGate=new object();
    private readonly Queue<byte[]> tail=new Queue<byte[]>();
    private readonly ProcessStartInfo info;
    private readonly string path;
    private readonly Func<string,DiskWork,FileStream> createFile;
    private readonly Func<SafeHandle,long> readBirth;
    private readonly Func<SafeHandle,string> creationId;
    private readonly DiskWork worker;
    private readonly OwnerBudget owner;
    private DiskWork watcher;
    private SafeFileHandle origin,custody;
    private Stream input;
    private SafeHandle pipe;
    private uint pid;
    private long birth;
    private string fileId,registeredSlot;
    private Handles registeredSet;
    private double stageEnd,operatingEnd,inclusive,exitSeen=-1,eof=-1;
    private bool sealedPipe,aborted;
    private Exception sealError,releaseError;
    private RawReceipt receipt;
    internal RawReceipt ObservedBytes {get{return Volatile.Read(ref receipt);}}
    public string Path { get { return path; } }
    public double FirstExit { get { lock(readGate) return exitSeen; } }
    public double PipeEof { get { lock(readGate) return eof; } }
    public double EffectiveEnd { get { return worker.Limit; } }
    public string CaptureStatus {
        get {
            lock(readGate) {
                if(sealError!=null) return "truncated";
                if(worker.Faults.Length!=0 || (watcher!=null && watcher.Faults.Length!=0)) return "partial_disk_or_pipe_failure";
                if(receipt!=null) return "exit_sealed";
                if(aborted) return "interrupted";
                return attached.IsSet ? "capturing" : "unattached";
            }
        }
    }
    public double PipeCutoff {
        get { lock(readGate) return Math.Min(worker.Limit,registeredSet!=null ? operatingEnd :
            (exitSeen<0 ? stageEnd : Math.Min(stageEnd,exitSeen+0.025))); }
    }
    public bool Retired { get { return released.IsSet; } }
    public bool Registered { get { lock(readGate) return registeredSet!=null; } }
    public DiskFault[] Faults {
        get {
            var all=new List<DiskFault>(worker.Faults);
            if (watcher!=null) all.AddRange(watcher.Faults);
            return all.ToArray();
        }
    }
    public void ThrowIfFault() { worker.ThrowIfFault(); if(watcher!=null) watcher.ThrowIfFault();
        lock(readGate) if(sealError!=null) ExceptionDispatchInfo.Capture(sealError).Throw();
    }
    private RawStderr(ProcessStartInfo info,string path,double openEnd,double inclusiveEnd,
                      Func<string,DiskWork,FileStream> create,Func<SafeHandle,long> readBirth,Func<SafeHandle,string> creationId) {
        this.info=info; this.path=path; createFile=create; this.readBirth=readBirth; this.creationId=creationId;
        stageEnd=openEnd; operatingEnd=openEnd; inclusive=inclusiveEnd;
        owner=OwnerBudget.Current;
        worker=new DiskWork(inclusiveEnd,Pump,path);
        if(OwnerBudget.Current!=null && OwnerBudget.Current.Capture==null) OwnerBudget.Current.Capture=this;
        try { worker.Observe(opened,openEnd); } catch { Dispose(); throw; }
    }
    private static long NativeBirth(SafeHandle h) {
        long created,exit,k,u;
        if (!Win.GetRetainedTimes(h,out created,out exit,out k,out u)) throw new Win32Exception();
        return created;
    }
    public static RawStderr Prepare(ProcessStartInfo info,string path,double openEnd,double inclusiveEnd) {
        return Prepare(info,path,openEnd,inclusiveEnd,Files.OpenNew,NativeBirth);
    }
    internal static RawStderr Prepare(ProcessStartInfo info,string path,double openEnd,double inclusiveEnd,
                                      Func<string,DiskWork,FileStream> create,Func<SafeHandle,long> readBirth=null,Func<SafeHandle,string> creationId=null) {
        if(info==null || info.UseShellExecute) throw new ArgumentException("Direct process start info is required.");
        string leaf=System.IO.Path.GetFileName(path);
        if(!System.Text.RegularExpressions.Regex.IsMatch(leaf,@"(?:^|[._-])stderr(?:\.(?:txt|bin))?\z",System.Text.RegularExpressions.RegexOptions.IgnoreCase))
            throw new ArgumentException("The raw output name must identify it as stderr evidence.");
        Clock.Before(Math.Min(openEnd,inclusiveEnd));
        var capture=new RawStderr(info,path,openEnd,inclusiveEnd,create,readBirth ?? NativeBirth,creationId ?? Files.Id);
        info.RedirectStandardError=true;
        return capture;
    }
    public void Attach(Process process) {
        if(aborted || attached.IsSet || process==null || !Object.ReferenceEquals(info,process.StartInfo))
            throw new InvalidOperationException("A single matching supervisor start is required.");
        worker.Check();
        var stream=process.StandardError.BaseStream;
        var prop=stream.GetType().GetProperty("SafeFileHandle") ?? stream.GetType().GetProperty("SafePipeHandle");
        var h=prop==null ? null : prop.GetValue(stream,null) as SafeHandle;
        if(h==null || h.IsInvalid || h.IsClosed) throw new IOException("Missing direct stderr pipe.");
        input=stream; pipe=h; attached.Set(); // Start preserving bytes before any process identity query.
        try {
            origin=Files.Retain(process.SafeHandle);
            watcher=new DiskWork(inclusive,Watch,path);
            pid=checked((uint)process.Id); birth=readBirth(origin);
        } finally { identityReady.Set(); }
    }
    public void Register(Handles handles,string supervisorSlot,double end) {
        lock(readGate) {
            Clock.Before(end);
            if(origin==null || birth<=0 || registeredSet!=null || exitSeen>=0)
                throw new InvalidDataException("The stderr source was not registered while live.");
            handles.BindSupervisor(supervisorSlot,origin.DangerousGetHandle(),pid,birth,true,end);
            registeredSet=handles; registeredSlot=supervisorSlot; handles.Follow(this);
            if(owner!=null) owner.Admit(handles,true);
        }
    }
    public void CheckOrigin(Handles handles,string slot,double end) {
        lock(readGate) {
            if(origin==null || !Object.ReferenceEquals(registeredSet,handles) || registeredSlot!=slot)
                throw new InvalidDataException("Raw stderr and the registered supervisor differ.");
            handles.BindSupervisor(slot,origin.DangerousGetHandle(),pid,birth,false,end);
        }
    }
    public void Stage(double end) {
        Clock.Finite(end);
        lock(readGate) { stageEnd=end; operatingEnd=Math.Min(end,worker.Limit); }
    }
    public void Earlier(double reportEnd) {
        worker.Shorten(reportEnd); if(watcher!=null) watcher.Shorten(reportEnd);
        lock(readGate) { operatingEnd=Math.Min(reportEnd,worker.Limit); }
    }
    internal bool Owns(IntPtr h) { return origin!=null && !origin.IsClosed && Win.CompareObjectHandles(h,origin.DangerousGetHandle()); }
    internal Func<bool> AutomaticPoll=null;
    internal Action BeforeFinalPeek=null;
    internal Action AfterRelease=null;
    private byte[] ReadAvailable(int maximum) {
        uint available,n;
        if(!Win.PeekNamedPipe(pipe,IntPtr.Zero,0,IntPtr.Zero,out available,IntPtr.Zero)) {
            int error=Marshal.GetLastWin32Error();
            if(error!=109) throw new Win32Exception(error);
            if(eof<0) eof=Clock.Now;
            return null;
        }
        if(available==0 || maximum==0) return null;
        var bytes=new byte[Math.Min(available,(uint)Math.Min(Files.Block,maximum))];
        if(!Win.ReadFile(pipe,bytes,(uint)bytes.Length,out n,IntPtr.Zero)) throw new Win32Exception();
        if(n==0) throw new IOException("Empty read with pending stderr bytes.");
        if(n!=bytes.Length) Array.Resize(ref bytes,(int)n);
        return bytes;
    }
    private void FailSeal(Exception error) {
        if(sealError==null) {
            sealError=error; var f=DiskFault.Capture("seal supervisor stderr",error);
            if(owner!=null) owner.Record(f,path,false,false);
        }
        sealedPipe=true;
    }
    private void Incomplete(string reason) {
        FailSeal(new IOException("Truncated supervisor stderr: "+reason));
    }
    // Exactly one bounded, nonblocking final poll at registered exit. A preregistration
    // writer can be observed only inside the original 25 ms window.
    private void ObserveExitLocked() {
        try { PollLocked(); } catch(Exception error) { FailSeal(error); }
    }
    private void PollLocked() {
        if(sealedPipe || origin==null) return;
        if(exitSeen<0) {
            uint state=Win.WaitRetained(origin,0);
            if(state==258) return;
            if(state!=0) throw new Win32Exception();
            exitSeen=Clock.Now;
        }
        bool registered=registeredSet!=null;
        double cut=Math.Min(worker.Limit,registered ? operatingEnd : Math.Min(stageEnd,exitSeen+0.025));
        if(Clock.Now>=cut) { Incomplete("the original exit observation window expired"); return; }
        int allowance=32768;
        // Re-probe the actual pipe even if EOF had been noticed before process exit.
        double oldEof=eof; eof=-1;
        if(BeforeFinalPeek!=null) BeforeFinalPeek();
        while(allowance>0) {
            var bytes=ReadAvailable(allowance);
            if(bytes==null) break;
            tail.Enqueue(bytes); allowance-=bytes.Length;
        }
        if(allowance==0) ReadAvailable(0); // Can witness EOF without consuming another byte.
        if(eof>=0 && Clock.Now<cut) { sealedPipe=true; return; }
        if(oldEof>=0 && eof<0) { Incomplete("the earlier EOF could not be reobserved at exit"); return; }
        if(registered) Incomplete("a writer or unread data remained at registered exit");
    }
    public bool PollSupervisorExit() { lock(readGate) { ObserveExitLocked(); return exitSeen>=0; } }
    private void Watch(DiskWork work) {
        while(true) {
            work.Check();
            lock(readGate) { if(AutomaticPoll==null || AutomaticPoll()) ObserveExitLocked(); if(sealedPipe) return; }
            Thread.Sleep(1);
        }
    }
    private void Pump(DiskWork work) {
        var file=createFile(path,work); string sha=null; long count=0;
        Companion.WithClose(delegate {
            fileId=creationId(file.SafeFileHandle); custody=Files.Retain(file.SafeFileHandle);
            opened.Set();
            while(!attached.IsSet) { work.Check(); attached.Wait(2); }
            using(var hash=SHA256.Create()) {
                while(true) {
                    work.Check(); byte[] bytes=null;
                    lock(readGate) {
                        if(tail.Count!=0) bytes=tail.Dequeue();
                        else if(sealedPipe) break;
                        else {
                            if(AutomaticPoll==null || AutomaticPoll()) ObserveExitLocked();
                            if(tail.Count!=0) bytes=tail.Dequeue();
                            else if(!sealedPipe && eof<0) bytes=ReadAvailable(Files.Block);
                            if(identityReady.IsSet && origin==null && eof>=0) sealedPipe=true; // Unverified raw bytes only.
                        }
                    }
                    if(bytes==null) { Thread.Sleep(1); continue; }
                    work.Check(); file.Write(bytes,0,bytes.Length); work.Check();
                    hash.TransformBlock(bytes,0,bytes.Length,null,0); count=checked(count+bytes.Length);
                }
                work.Check(); file.Flush(true); work.Check();
                if(file.Length!=count) throw new IOException("Raw stderr size differs after flush.");
                hash.TransformFinalBlock(new byte[0],0,0); sha=Files.Hex(hash.Hash);
            }
        },"file","close raw supervisor stderr",file.Dispose,work,"write or flush raw supervisor stderr");
        if(sealError!=null) throw sealError;
        while(!identityReady.IsSet) { work.Check(); identityReady.Wait(1); }
        work.Check();
        receipt=new RawReceipt(path,fileId,count,sha,pid,birth,exitSeen,eof);
    }
    public RawReceipt Finish(double end) {
        if(aborted || !attached.IsSet) throw new InvalidOperationException("Unattached or aborted stderr has no EOF proof.");
        try { worker.Wait(end); if(watcher!=null) watcher.Wait(end); ThrowIfFault(); } catch { aborted=true; throw; }
        if(receipt==null) throw new IOException("Raw stderr evidence is incomplete.");
        return receipt;
    }
    internal SafeFileHandle Lease(double end) { Verify(end); return Files.Retain(custody); }
    public FileReceipt Verify(double end) {
        ThrowIfFault();
        if(receipt==null || custody==null || custody.IsClosed || aborted || exitSeen<0 || !sealedPipe)
            throw new InvalidDataException("No held, exit-sealed stderr file.");
        var check=new DiskWork(Math.Min(end,worker.Limit),delegate(DiskWork work) {
            if(Files.Id(custody)!=receipt.FileIdentity) throw new InvalidDataException("Raw custody changed.");
            work.Publication=Files.Reopen(path,receipt.FileIdentity,receipt.Bytes,receipt.Sha256,work);
        },path);
        check.Wait(end); return check.Publication;
    }
    public void Dispose() {
        lock(releaseGate) {
            if(aborted && releasing) return;
            aborted=true;
            bool drain; lock(readGate) drain=sealedPipe && sealError!=null && Clock.Now<worker.Limit;
            if(!drain && !worker.Done) worker.Cancel(); if(watcher!=null && !watcher.Done) watcher.Cancel();
            if(releasing) return;
            releasing=true;
            if(owner!=null) owner.StartRetirement();
            var thread=new Thread(delegate() {
                var previous=OwnerBudget.Enter(owner);
                try {
                    worker.Retire(); if(watcher!=null) watcher.Retire();
                    try { if(input!=null) input.Dispose(); }
                    finally { try { if(custody!=null) custody.Dispose(); } finally { if(origin!=null) origin.Dispose(); } }
                    if(AfterRelease!=null) AfterRelease();
                } catch(Exception error) { releaseError=error; worker.Remember("release stderr custody",error); }
                finally { released.Set(); if(owner!=null) owner.EndRetirement(); OwnerBudget.Enter(previous); }
            });
            thread.IsBackground=true;
            try{thread.Start();}catch{if(owner!=null) owner.EndRetirement();released.Set();throw;}
        }
    }
    private bool releasing;
    public void CloseBefore(double end) {
        Dispose();
        while(!released.IsSet) { Clock.Before(end); released.Wait(Math.Min(10,Clock.Milliseconds(end))); }
        if(releaseError!=null) ExceptionDispatchInfo.Capture(releaseError).Throw();
        Clock.Before(end);
    }
}
}
"""

_OWNER_FUNCTIONS = r"""
function New-S2SOwnerEvidence([string]$Prefix, [double]$StageEnd, [double]$InclusiveEnd, [string]$RecoveryPrefix) {
    [S2SOwnerCloseout.Clock]::Before($StageEnd)
    [S2SOwnerCloseout.Clock]::Before($InclusiveEnd)
    if ([string]::IsNullOrWhiteSpace($Prefix) -or -not [IO.Path]::IsPathRooted($Prefix)) {
        throw 'Use an absolute per-attempt evidence prefix.'
    }
    $state=[pscustomobject]@{
        Prefix=$Prefix; RecoveryPrefix=$RecoveryPrefix; Attempt=[guid]::NewGuid().ToString('D')
        StageEnd=$StageEnd; InclusiveEnd=$InclusiveEnd; EarlierFault=$null; EmergencyCuts=$null; Operation='owner.work'
        Errors=[Collections.Generic.List[object]]::new(); Writes=[Collections.Generic.List[object]]::new()
        Budget=[S2SOwnerCloseout.OwnerBudget]::new($InclusiveEnd); Release=$null
        SeenFaults=[Collections.Generic.HashSet[string]]::new(); Scheduled=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        WitnessChanges=[Collections.Generic.HashSet[string]]::new()
        Handles=$null; Stderr=$null; RawReceipt=$null; StderrBound=$false; Proof=$null; Primary=$null; Uncertain=$false; Used=$false
    }
    $state.Budget.Configure($state.Attempt,$Prefix,$RecoveryPrefix)
    return $state
}
function Set-S2SOwnerEarlierFault($State, [double]$Failure) {
    if ([double]::IsNaN($Failure) -or [double]::IsInfinity($Failure)) {
        throw 'The authenticated emergency origin must be finite.'
    }
    $State.Budget.Earlier($Failure)
    if ($null -eq $State.EarlierFault -or $Failure -lt $State.EarlierFault) { $State.EarlierFault=$Failure }
    $sample=if($null -ne $State.Primary){ $State.Primary.monotonic }else{ [S2SOwnerCloseout.Clock]::Now }
    $candidate=[S2SOwnerCloseout.Clock]::Emergency($State.StageEnd,$State.InclusiveEnd,$sample,$State.EarlierFault)
    if ($null -eq $State.EmergencyCuts) { $State.EmergencyCuts=$candidate }
    if ($null -ne $State.EmergencyCuts) {
        for ($i=0; $i -lt $candidate.Count; $i++) {
            $State.EmergencyCuts[$i]=[Math]::Min($State.EmergencyCuts[$i],$candidate[$i])
        }
        $State.Budget.Shorten($State.EmergencyCuts[3])
        if($null -ne $State.Stderr) { $State.Stderr.Earlier($State.EmergencyCuts[3]) }
        foreach ($write in $State.Writes) { $write.job.Shorten($State.EmergencyCuts[3]) }
    }
}
function New-S2SOwnerError($State, [string]$Role, [string]$Operation, $ErrorRecord, [string]$Parent, $Companion) {
    $sample=[S2SOwnerCloseout.Clock]::Now
    $utc=[datetime]::UtcNow.ToString('o', [Globalization.CultureInfo]::InvariantCulture)
    if ($null -ne $Companion) { $sample=$Companion.Monotonic; $utc=$Companion.Utc }
    $related=[Collections.Generic.List[object]]::new()
    $shortened=[Collections.Generic.List[string]]::new()
    function Limit-S2SErrorText([string]$Text, [string]$Field) {
        if ($Text.Length -le 2048) { return $Text }
        $keep=$Text.Substring(0,2048)
        $total=[Text.Encoding]::UTF8.GetByteCount($Text); $kept=[Text.Encoding]::UTF8.GetByteCount($keep)
        $shortened.Add($Field + ' omitted UTF-8 bytes ' + ($total-$kept) + ' of ' + $total)
        return $keep
    }
    $background=$null
    $chain=[Collections.Generic.List[object]]::new()
    $walk=[S2SOwnerCloseout.ExceptionWalk]::new($ErrorRecord.Exception)
    foreach($exception in $walk.Nodes) {
        foreach ($item in [S2SOwnerCloseout.Companion]::For($exception)) { $related.Add($item) }
        $fact=[S2SOwnerCloseout.DiskFault]::For($exception)
        if($null -ne $fact) {
            $null=$State.SeenFaults.Add($fact.Id)
            if($null -eq $background) { $background=$fact; $sample=$fact.Monotonic; $utc=$fact.Utc }
        }
        $native=$null; $cutoff=$null
        if ($exception -is [S2SOwnerCloseout.OwnerTimeoutException]) {
            $cutoff=$exception.Cutoff
            if ($Role -ceq 'primary') { Set-S2SOwnerEarlierFault $State $cutoff }
        }
        if ($exception -is [ComponentModel.Win32Exception]) { $native=$exception.NativeErrorCode }
        elseif (($exception.HResult -band 0x7fff0000) -eq 0x00070000) { $native=$exception.HResult -band 65535 }
        $message=if($chain.Count -lt 12){Limit-S2SErrorText $exception.Message ('exception.'+$chain.Count)}else{$null}
        $chain.Add([ordered]@{
            type=$exception.GetType().FullName; hresult=$exception.HResult; native_code=$native; cutoff=$cutoff
            message=$message; message_utf8_bytes=[Text.Encoding]::UTF8.GetByteCount([string]$exception.Message)
            source=(Limit-S2SErrorText $exception.Source 'exception.source')
        })
    }
    if($chain.Count -gt 12){$shortened.Add('Messages beyond the first 12 exception nodes retained as native cores only: '+($chain.Count-12))}
    if($walk.SkippedEdges -gt 0){$shortened.Add('Exception graph stopped at 256 nodes; unvisited child edges '+$walk.SkippedEdges+'; further descendants unknown')}
    $invocation=$ErrorRecord.InvocationInfo
    $script=$null; $command=$null; $line=$null; $column=$null; $sourceLine=$null
    if ($null -ne $invocation) {
        $script=Limit-S2SErrorText $invocation.ScriptName 'script'
        $command=Limit-S2SErrorText $invocation.InvocationName 'invocation'
        $sourceLine=Limit-S2SErrorText $invocation.Line 'source_line'
        $line=$invocation.ScriptLineNumber
        $column=$invocation.OffsetInLine
    }
    $primaryId=if ($null -ne $State.Primary) { $State.Primary.id } else { $null }
    $faultOperation=if($null -ne $background){$background.Operation}else{$null}
    $record=[ordered]@{
        origin_fault_id=if($null -ne $background){$background.Id}else{$null}
        worker_operation=$faultOperation; native_companion=($Companion -is [S2SOwnerCloseout.Companion])
        id=[guid]::NewGuid().ToString('D'); attempt=$State.Attempt; role=$Role; primary_id=$primaryId
        parent_id=$Parent; operation=(Limit-S2SErrorText $Operation 'operation'); monotonic=$sample; utc=$utc
        error_id=(Limit-S2SErrorText $ErrorRecord.FullyQualifiedErrorId 'fully_qualified_id')
        category=(Limit-S2SErrorText ([string]$ErrorRecord.CategoryInfo) 'category')
        detail=(Limit-S2SErrorText ([string]$ErrorRecord.ErrorDetails) 'error_details')
        script=$script; line=$line; column=$column; invocation=$command; source_line=$sourceLine
        script_stack=(Limit-S2SErrorText $ErrorRecord.ScriptStackTrace 'script_stack')
        exceptions=$chain.ToArray(); abbreviated=$shortened.ToArray()
    }
    if ($Role -ceq 'primary') {
        $record.id=$State.Budget.PrimaryId
        $record.primary_id=$record.id
        $State.Primary=$record
    }
    $State.Errors.Add($record)
    foreach ($item in $related) {
        $extra=[Management.Automation.ErrorRecord]::new($item.Error,'OwnerCloseoutCleanup',[Management.Automation.ErrorCategory]::CloseError,$null)
        $null=New-S2SOwnerError $State $item.Role $item.Operation $extra $record.id $item
    }
    return $record
}
function Get-S2SOwnerStderrStatus($State) {
    $path=if ($null -ne $State.Stderr) { $State.Stderr.Path } else { $null }
    if ($null -eq $State.RawReceipt) {
        if($null -eq $State.Stderr){return [ordered]@{path=$path; complete=$false; status='unattached'; registered_supervisor=$false; bytes=$null; sha256=$null}}
        return [ordered]@{path=$path; complete=$false; status=$State.Stderr.CaptureStatus; registered_supervisor=$false; bytes=$null; sha256=$null;
            exit_observed=$State.Stderr.FirstExit; exit_cutoff=$State.Stderr.PipeCutoff; eof_observed=$State.Stderr.PipeEof}
    }
    return [ordered]@{path=$path; complete=$true; status='complete'; registered_supervisor=$State.StderrBound; bytes=$State.RawReceipt.Bytes; sha256=$State.RawReceipt.Sha256;
        file_identity=$State.RawReceipt.FileIdentity; eof_observed=$State.RawReceipt.EofObservation; exit_observed=$State.RawReceipt.ExitObservation;
        source_pid=$State.RawReceipt.SourcePid; source_birth=$State.RawReceipt.SourceBirth}
}
function Get-S2SObservedProcesses($State) {
    $known=$State.Budget.OriginalRegistry
    if($null -eq $known){$known=$State.Handles}
    if ($null -ne $known) { $known.Witnesses }
}
function Publish-S2SProcessLedger($State,[double]$End) {
    if($null -eq $State.Handles -or [S2SOwnerCloseout.Clock]::Now -ge $End){return}
    try {$State.Handles.ObserveAvailable($End)}
    catch {
        if($State.WitnessChanges.Add('failed observation')){
            $event=New-S2SOwnerError $State 'fallback' 'refresh retained process exits' $_ $State.Primary.id
            Start-S2SOwnerErrorFile $State $event $End
        }
    }
    foreach($row in $State.Handles.Witnesses) {
        if($State.WitnessChanges.Add($row.Slot+'|'+$row.Status)) {
            $entry=@{id=[guid]::NewGuid().ToString('D'); role='process'; primary_id=$State.Primary.id;
                parent_id=$State.Primary.id; operation='observe '+$row.Slot; witness=$row; exceptions=@(); monotonic=[S2SOwnerCloseout.Clock]::Now;
                utc=[datetime]::UtcNow.ToString('o'); abbreviated=@(); worker_operation=$null; script=$null; line=$null; column=$null}
            Start-S2SOwnerErrorFile $State $entry $End
        }
    }
}
function Get-S2SProcessCore($Row) {
    $core=[ordered]@{Slot=$Row.Slot; RegistrationUuid=$Row.RegistrationUuid; ClaimSha256=$Row.ClaimSha256;
        Pid=$Row.Pid; BirthFileTime=$Row.BirthFileTime; WitnessedHandle=$Row.WitnessedHandle; LiveWitness=$Row.LiveWitness;
        Status=$Row.Status; ActualExit=$Row.ActualExit; ExitObservation=$Row.ExitObservation}
    foreach($name in @('Slot','ExpectedImage','ObservedImage')){
        $value=[string]$Row.$name
        if($value.Length -le 256){$core[$name]=$value;continue}
        $bytes=[Text.Encoding]::UTF8.GetBytes($value); $hash=[Security.Cryptography.SHA256]::Create()
        try {$core[$name]=[ordered]@{utf8_bytes=$bytes.Length;sha256=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}}
        finally {$hash.Dispose()}
    }
    return $core
}
function Get-S2SOwnerCore($Record) {
    $chain=@(foreach($item in $Record.exceptions) {
        [ordered]@{type=$item.type; hresult=$item.hresult; native_code=$item.native_code; cutoff=$item.cutoff}
    })
    [ordered]@{id=$Record.id; primary_id=$Record.primary_id; parent_id=$Record.parent_id; role=$Record.role;
        operation=$Record.operation; worker_operation=$Record.worker_operation; monotonic=$Record.monotonic; utc=$Record.utc;
        script=$Record.script; line=$Record.line; column=$Record.column; exceptions=$chain; abbreviated=$Record.abbreviated}
}
function Get-S2SOwnerBytes($State,$Record,[bool]$Summary) {
    $raw=Get-S2SOwnerStderrStatus $State
    $ids=@(Get-S2SObservedProcesses $State)
    if($Record.role -ceq 'process'){$ids=@($Record.witness)}
    $companions=@($State.Errors | Where-Object {$_.parent_id -ceq $Record.id})
    if($Summary) {
        $details=[ordered]@{attempt=$State.Attempt; uncertain=$true; primary_id=$State.Primary.id; stderr=$raw;
            processes=$ids; errors=@($State.Errors | Select-Object -First 64); total_records=$State.Errors.Count; omitted_records=[Math]::Max(0,$State.Errors.Count-64)}
    } else {
        $details=[ordered]@{primary=$State.Primary; error=$Record; stderr=$raw; processes=$ids;
            companions=@($companions | Select-Object -First 16); total_companions=$companions.Count; omitted_companions=[Math]::Max(0,$companions.Count-16)}
    }
    $details.encoded_scope='Selected bounded records and fields; unvisited logical inputs are counted or identified separately.'
    $json=($details | ConvertTo-Json -Compress -Depth 9)+[char]10
    $size=[Text.Encoding]::UTF8.GetByteCount($json)
    if($size -gt 1048576) {
        # Keep the native values and failure anchors even when JSON escaping makes
        # a normally sized text much larger. Each event also has its own named file.
        if($Summary) {
            $small=[ordered]@{attempt=$State.Attempt; uncertain=$true; primary_id=$State.Primary.id; stderr=$raw;
                errors=@($State.Errors | Select-Object -First 4 | ForEach-Object {Get-S2SOwnerCore $_});
                total_records=$State.Errors.Count; omitted_records=[Math]::Max(0,$State.Errors.Count-4)}
        } else {
            $small=[ordered]@{primary=(Get-S2SOwnerCore $State.Primary); error=(Get-S2SOwnerCore $Record); stderr=$raw; total_companions=$companions.Count; omitted_companions=$companions.Count}
        }
        $small.encoded_scope='Selected bounded records and fields before compaction; omitted logical inputs have no measured encoded total.'
        $small.processes=@($ids | Select-Object -First 64 | ForEach-Object {Get-S2SProcessCore $_})
        $small.total_processes=$ids.Count; $small.omitted_processes=[Math]::Max(0,$ids.Count-64)
        $small.original_encoded_bytes=$size
        # Reserve a fixed byte width for the count itself so it gives the exact
        # difference between the two serialized payloads, including JSON escaping.
        $small.omitted_encoded_bytes=[int]::MaxValue
        $trial=($small | ConvertTo-Json -Compress -Depth 7)+[char]10
        $omitted=$size-[Text.Encoding]::UTF8.GetByteCount($trial)
        $small.omitted_encoded_bytes=$omitted
        $digits=$omitted.ToString([Globalization.CultureInfo]::InvariantCulture).Length
        $json=($small | ConvertTo-Json -Compress -Depth 7)+(' '*(10-$digits))+[char]10
    }
    if([Text.Encoding]::UTF8.GetByteCount($json) -gt 1048576) {throw 'Bounded diagnostic core exceeded its limit.'}
    return ,([Text.Encoding]::UTF8.GetBytes($json))
}
function Get-S2SOwnerDestinations($State) {
    $State.Prefix
    if($State.RecoveryPrefix -and -not [string]::Equals($State.Prefix,$State.RecoveryPrefix,[StringComparison]::OrdinalIgnoreCase)) {
        $State.RecoveryPrefix
    }
}
function Get-S2SOwnerReportTargets($State,[string]$Failed) {
    $destinations=@(Get-S2SOwnerDestinations $State)
    if($destinations.Count -eq 1){return $destinations[0]}
    $destinations | Where-Object {$_ -ine $Failed}
}
function Start-S2SOwnerErrorFile($State,$Record,[double]$End,[string]$OnlyPrefix,[bool]$Forward=$true,[bool]$Summary=$false) {
    $destinations=if($OnlyPrefix){@($OnlyPrefix)}else{@(Get-S2SOwnerDestinations $State)}
    $immediate=[Collections.Generic.List[object]]::new()
    $bytes=$null
    foreach($dest in $destinations) {
        $path=if($Summary){$dest+'.errors.'+$State.Attempt+'.json'}else{$dest+'.'+$Record.role+'.'+$Record.id+'.json'}
        if(-not $State.Scheduled.Add($path)){continue}
        try {
            [S2SOwnerCloseout.Clock]::Before($End)
            if($null -eq $bytes){$bytes=Get-S2SOwnerBytes $State $Record $Summary}
            $job=[S2SOwnerCloseout.Files]::BeginDiagnostic($path,$bytes,$End)
            $State.Writes.Add([pscustomobject]@{job=$job; path=$path; parent=$Record.id; dest=$dest; forward=$Forward; settled=$false})
        } catch {
            $event=New-S2SOwnerError $State 'file' ('start '+$path) $_ $Record.id
            $immediate.Add(@{event=$event; dest=$dest})
        }
    }
    if(-not $Summary -and [S2SOwnerCloseout.Clock]::Now -lt $End){
        foreach($item in @($State.Errors | Where-Object {$_.native_companion -and $_.parent_id -ceq $Record.id})){
            Start-S2SOwnerErrorFile $State $item $End $OnlyPrefix $Forward
        }
    }
    if($Forward -and [S2SOwnerCloseout.Clock]::Now -lt $End) {
        foreach($failure in $immediate) {
            foreach($peer in @(Get-S2SOwnerReportTargets $State $failure.dest)) {
                Start-S2SOwnerErrorFile $State $failure.event $End $peer $false
            }
        }
    }
}
function Receive-S2SDiskEvents($State,[double]$End) {
    $all=@($State.Budget.Faults)
    if($null -ne $State.Stderr){$all+=@($State.Stderr.Faults)}
    foreach($fact in $all) {
        if($State.SeenFaults.Add($fact.Id)) {
            $er=[Management.Automation.ErrorRecord]::new($fact.Error,'OwnerDiskFault',[Management.Automation.ErrorCategory]::WriteError,$null)
            $event=New-S2SOwnerError $State 'file' $fact.Operation $er $State.Primary.id $fact
            Start-S2SOwnerErrorFile $State $event $End
        }
    }
}
function Receive-S2SOwnerWrites($State,[double]$End) {
    foreach($write in $State.Writes.ToArray()) {
        if($write.settled){continue}
        $faults=@($write.job.Faults)
        foreach($fact in $faults) {
            if(-not $State.SeenFaults.Add($fact.Id)){continue}
            $er=[Management.Automation.ErrorRecord]::new($fact.Error,'OwnerEvidenceWrite',[Management.Automation.ErrorCategory]::WriteError,$null)
            $event=New-S2SOwnerError $State 'file' ('publish '+$write.path) $er $write.parent $fact
            if($write.forward -and [S2SOwnerCloseout.Clock]::Now -lt $End){
                foreach($peer in @(Get-S2SOwnerReportTargets $State $write.dest)){
                    Start-S2SOwnerErrorFile $State $event $End $peer $false
                }
            }
        }
        if(-not $write.job.Done){continue}
        if($write.job.Faults.Count -ne $faults.Count){continue}
        if($faults.Count -gt 0){$write.settled=$true;continue}
        try { $write.job.Wait($End); $write.settled=$true }
        catch {
            # A fault recorded between the snapshot and Wait is collected on the
            # next pass. An expired observation is kept separately for this target.
            if($write.job.Faults.Count -ne 0){continue}
            $write.settled=$true
            $event=New-S2SOwnerError $State 'file' ('observe '+$write.path) $_ $write.parent
            if($write.forward -and [S2SOwnerCloseout.Clock]::Now -lt $End){
                foreach($peer in @(Get-S2SOwnerReportTargets $State $write.dest)){
                    Start-S2SOwnerErrorFile $State $event $End $peer $false
                }
            }
        }
    }
}
function Invoke-S2SOwnerRecoveryStep($State,[string]$Operation,[double]$End,[scriptblock]$Action,[string]$Role='fallback') {
    if($null -eq $State.Primary -or $null -eq $State.EmergencyCuts){throw 'A captured primary is required.'}
    try {
        $State.Operation=$Operation
        $cut=[Math]::Min($End,$State.EmergencyCuts[3])
        [S2SOwnerCloseout.Clock]::Before($cut)
        & $Action $State $cut
        [S2SOwnerCloseout.Clock]::Before([Math]::Min($cut,$State.EmergencyCuts[3]))
    } catch {
        $event=New-S2SOwnerError $State $Role $State.Operation $_ $State.Primary.id
        Start-S2SOwnerErrorFile $State $event $State.EmergencyCuts[3]
    }
}
function Register-S2SOwnerSupervisor($State,[string]$Slot,[double]$End) {
    $State.Stderr.Stage($State.StageEnd)
    $State.Stderr.Register($State.Handles,$Slot,[Math]::Min($End,$State.InclusiveEnd))
}
function Set-S2SOwnerStage($State,[double]$VerifiedEnd) {
    $State.StageEnd=$VerifiedEnd; $State.Budget.SetStage($VerifiedEnd)
    if($null -ne $State.Stderr){$State.Stderr.Stage($VerifiedEnd)}
    if($null -ne $State.EarlierFault){Set-S2SOwnerEarlierFault $State $State.EarlierFault}
}
function Confirm-S2SOwnerObjects($State,[string[]]$ExpectedSlots,[string]$SupervisorSlot,[double]$Cut,[string]$Mode) {
    if ($State.Uncertain -or $null -eq $State.Handles -or $null -eq $State.Stderr) {
        throw 'Owner process and stderr evidence is incomplete.'
    }
    $State.Operation='observe registered exits'
    $processes=$State.Handles.Exits($ExpectedSlots,$Cut)
    $exits=[Collections.Generic.Dictionary[string,uint32]]::new([StringComparer]::Ordinal)
    foreach($slot in $ExpectedSlots) { $exits.Add($slot,$processes[$slot].ActualExit) }
    $State.Operation='observe exit-sealed durable stderr EOF'
    $raw=$State.Stderr.Finish($Cut)
    $State.RawReceipt=$raw
    $State.Operation='bind supervisor stderr to the registered live handoff'
    if(-not $processes.ContainsKey($SupervisorSlot) -or $processes[$SupervisorSlot].Pid -ne $raw.SourcePid -or
       $processes[$SupervisorSlot].BirthFileTime -ne $raw.SourceBirth){throw 'Raw stderr and the registered supervisor differ.'}
    $State.Stderr.CheckOrigin($State.Handles,$SupervisorSlot,$Cut)
    $State.Operation='verify held raw file identity, length and digest'
    $disk=$State.Stderr.Verify($Cut)
    [S2SOwnerCloseout.Clock]::Before($Cut)
    $State.StderrBound=$true
    return [pscustomobject]@{mode=$Mode; cutoff=$Cut; exits=$exits; processes=$processes; stderr=$raw; raw_file=$disk; preliminary=$true}
}
function Confirm-S2SOwnerEvidence($State,[string[]]$ExpectedSlots,[string]$SupervisorSlot,[double]$End,[string]$WorkerSlot) {
    $State.Proof=$null
    if($null -ne $State.EarlierFault){throw 'An authenticated earlier fault prevents ordinary acceptance.'}
    $cut=[Math]::Min($End,[Math]::Min($State.StageEnd,$State.InclusiveEnd))
    $candidate=Confirm-S2SOwnerObjects $State $ExpectedSlots $SupervisorSlot $cut 'ordinary'
    if($candidate.exits[$SupervisorSlot] -in @(27,28,29)){throw 'The reserved supervisory exit requires its registered disposition.'}
    $State.Budget.Confirm($State.Handles,$State.Stderr,$ExpectedSlots,$SupervisorSlot,$WorkerSlot,'ordinary',$cut,0,0,$candidate.stderr,$candidate.raw_file)
    $State.Proof=$State.Budget.Terminal
}
function Test-S2SClockNumber($Value) {
    return (($Value -is [double] -or $Value -is [single] -or $Value -is [decimal] -or $Value -is [int] -or $Value -is [long]) -and
        -not [double]::IsNaN([double]$Value) -and -not [double]::IsInfinity([double]$Value))
}
function Test-S2SExitNumber($Value) {
    return (($Value -is [int] -or $Value -is [long] -or $Value -is [uint32]) -and $Value -ge 0 -and $Value -le [uint32]::MaxValue)
}
function Confirm-S2SEmergencyEvidence($State,[string[]]$ExpectedSlots,[string]$SupervisorSlot,[string]$WorkerSlot,
                                      $Alarm,$Finish,[double]$End) {
    # The launcher authenticates the frozen alarm and host_finish event files and
    # private-job, worker, census and phase evidence before supplying their data.
    $State.Proof=$null
    if($null -eq $State.EarlierFault -or $null -eq $State.Handles){throw 'Verified earliest failure and registration are required.'}
    foreach($event in @($Alarm,$Finish)){ $State.Handles.CheckClaim($event.registration_uuid,$event.claim_sha256) }
    foreach($v in @($Alarm.cutoff,$Finish.earliest_failure,$Finish.cutoff,$Finish.finished_monotonic)){
        if(-not (Test-S2SClockNumber $v)){throw 'An emergency clock value is missing or not a finite number.'}
    }
    if(-not (Test-S2SExitNumber $Finish.observed_worker_exit) -or -not (Test-S2SExitNumber $Finish.result.exit_code)){
        throw 'Missing or invalid registered emergency exits.'
    }
    $first=[double]$Alarm.cutoff
    if([double]::IsNaN($first) -or [double]::IsInfinity($first) -or $first -gt $State.EarlierFault -or
       $first -gt [S2SOwnerCloseout.Clock]::Now -or $Finish.mode -cne 'emergency' -or
       $Finish.earliest_failure -ne $first -or $Finish.result.purpose_met -isnot [bool] -or $Finish.result.purpose_met -or
       $Finish.result.exit_code -notin @(27,28)){throw 'Conflicting verified emergency disposition.'}
    Set-S2SOwnerEarlierFault $State $first
    $bound=$State.EmergencyCuts[3]
    if($Finish.cutoff -ne $bound){throw 'Emergency publication cutoff differs from the first fault.'}
    $cut=[Math]::Min($End,$bound)
    $candidate=Confirm-S2SOwnerObjects $State $ExpectedSlots $SupervisorSlot $cut 'emergency'
    $observed=$candidate.stderr.ExitObservation
    if(-not $candidate.processes.ContainsKey($WorkerSlot) -or $candidate.exits[$WorkerSlot] -ne $Finish.observed_worker_exit -or
       $candidate.exits[$SupervisorSlot] -ne $Finish.result.exit_code -or $observed -ge $cut -or
       [double]::IsNaN([double]$Finish.finished_monotonic) -or $Finish.finished_monotonic -lt $first -or
       $Finish.finished_monotonic -gt $observed){throw 'Emergency process exits or finished observation differ.'}
    $State.Budget.Confirm($State.Handles,$State.Stderr,$ExpectedSlots,$SupervisorSlot,$WorkerSlot,'emergency',$cut,$first,$bound,$candidate.stderr,$candidate.raw_file)
    $State.Proof=$State.Budget.Terminal
}
function Restore-S2SOwnerSources($State,$Budget) {
    $State.Budget=$Budget
    if($null -ne $Budget.OriginalRegistry){$State.Handles=$Budget.OriginalRegistry}
    if($null -ne $Budget.Capture){$State.Stderr=$Budget.Capture}
    if($null -ne $Budget.Terminal){$State.RawReceipt=$Budget.Terminal.stderr; $State.StderrBound=$true}
}
function Invoke-S2SOwnerBody($State,[scriptblock]$Work,[scriptblock]$Emergency,[scriptblock]$Deliver,[scriptblock]$Publish) {
    $ErrorActionPreference='Stop'
    if($State.Used){throw 'A closeout state is single use.'}
    $State.Used=$true; $budget=$State.Budget; $budget.SetStage($State.StageEnd)
    $lifetime=$budget.BeginInvocation(); $carried=@{error=$null; operation=$null; observed=$null}
    try {
        $initial=if($null -ne $State.EmergencyCuts){$State.EmergencyCuts[3]}else{[Math]::Min($State.StageEnd,$State.InclusiveEnd)}
        [S2SOwnerCloseout.Clock]::Before($initial)
        $ran=$lifetime.RunWork([Func[bool]]{
            try {$null=& $Work $State; return $true}
            catch {
                $carried.error=$_
                $carried.operation=$State.Operation
                $carried.observed=@{Monotonic=[S2SOwnerCloseout.Clock]::Now; Utc=[datetime]::UtcNow.ToString('o')}
                return $false
            }
        })
        if(-not $ran){throw $carried.error}
        if($null -eq $budget.Terminal -or -not [object]::ReferenceEquals($budget,$State.Budget) -or
           -not [object]::ReferenceEquals($budget.Terminal,$State.Proof)){throw 'The owner has incomplete or displaced terminal proof.'}
        $budget.Terminal.Check($State.Handles,$State.Stderr)
        $budget.ThrowWorkFault()
        if($State.Proof.mode -ceq 'ordinary' -and $null -ne $State.EarlierFault){throw 'An earlier fault displaced ordinary closeout.'}
        if($State.Proof.mode -ceq 'emergency' -and ($State.Proof.first_fault -ne $State.EarlierFault -or
           $State.Proof.report_limit -ne $State.EmergencyCuts[3])){throw 'An earlier fault displaced the verified emergency record.'}
        $cut=[Math]::Min($State.Proof.cutoff,$State.InclusiveEnd)
        if($State.Proof.mode -ceq 'ordinary'){$cut=[Math]::Min($cut,$State.StageEnd)}
        if($null -ne $State.EmergencyCuts){$cut=[Math]::Min($cut,$State.EmergencyCuts[3])}
        $callback=$null
        if($null -ne $Publish){
            $callback=[Action[S2SOwnerCloseout.PublicationGuard]]{param($guard)
                $State.Operation=$lifetime.Operation
                try {$null=& $Publish $guard}
                catch {
                    $carried.error=$_
                    $carried.operation=$State.Operation
                    $carried.observed=@{Monotonic=[S2SOwnerCloseout.Clock]::Now; Utc=[datetime]::UtcNow.ToString('o')}
                    throw
                }
            }
        }
        $State.Release=$lifetime.Finish($State.Handles,$State.Stderr,$State.Proof,$cut,$callback)
    } catch {
        $caught=$_
        $caughtAt=[pscustomobject]@{Monotonic=[S2SOwnerCloseout.Clock]::Now; Utc=[datetime]::UtcNow.ToString('o',[Globalization.CultureInfo]::InvariantCulture)}
        if($null -ne $carried.error){$caught=$carried.error; $caughtAt=$carried.observed}
        $caughtOperation=if(-not [string]::IsNullOrWhiteSpace($carried.operation)){$carried.operation}
            elseif($lifetime.Operation){$lifetime.Operation}else{$State.Operation}
        $State.Operation=$caughtOperation
        Restore-S2SOwnerSources $State $budget
        $first=$caught
        $other=$false
        $collected=@($budget.Faults)
        if($null -ne $State.Stderr){$collected+=@($State.Stderr.Faults)}
        if($collected.Count -gt 0) {
            $facts=@($collected | Where-Object {$_.Monotonic -le $caughtAt.Monotonic} | Sort-Object Monotonic)
            if($facts.Count -gt 0) {
                $inChain=$false; $ex=$caught.Exception
                while($null -ne $ex){if([object]::ReferenceEquals($ex,$facts[0].Error)){$inChain=$true;break};$ex=$ex.InnerException}
                if(-not $inChain) {
                    $first=[Management.Automation.ErrorRecord]::new($facts[0].Error,'OwnerDiskFault',[Management.Automation.ErrorCategory]::WriteError,$null)
                    $other=$true
                }
            }
        }
        $operation=if($other){$facts[0].Operation}else{$caughtOperation}
        $instant=if($other){$facts[0]}else{$caughtAt}
        $primary=New-S2SOwnerError $State 'primary' $operation $first '' $instant
        $State.Uncertain=$true; $State.Proof=$null; $State.Release=$null
        $earlier=if($null -eq $State.EarlierFault){$primary.monotonic}else{$State.EarlierFault}
        try { Set-S2SOwnerEarlierFault $State $earlier }
        catch {
            $null=New-S2SOwnerError $State 'fallback' 'validate emergency cutoff' $_ $primary.id
            $stop=[S2SOwnerCloseout.Clock]::Now; $State.EmergencyCuts=[double[]]@($stop,$stop,$stop,$stop)
        }
        $cuts=$State.EmergencyCuts
        $budget.Arm($primary.id,$primary.origin_fault_id)
        Start-S2SOwnerErrorFile $State $primary $cuts[3]
        if($other) {
            $event=New-S2SOwnerError $State 'fallback' $caughtOperation $caught $primary.id $caughtAt
            Start-S2SOwnerErrorFile $State $event $cuts[3]
        }
        if($null -ne $Emergency) {
            Invoke-S2SOwnerRecoveryStep $State 'emergency cleanup' $cuts[3] {
                param($s,$cut); & $Emergency $s $s.EmergencyCuts
            }
        }
        Restore-S2SOwnerSources $State $budget
        if($null -ne $State.Stderr -and $null -eq $State.RawReceipt) {
            Invoke-S2SOwnerRecoveryStep $State 'finish supervisor stderr' $cuts[3] {
                param($s,$cut)
                if(-not $s.Stderr.PollSupervisorExit()){throw 'Supervisor exit was not observed during recovery.'}
                $s.RawReceipt=$s.Stderr.Finish($cut)
            }
        }
        foreach($name in @('Stderr')) {
            try { if($null -ne $State.$name){$State.$name.Dispose()} }
            catch {
                $event=New-S2SOwnerError $State 'fallback' ('dispose '+$name) $_ $primary.id
                Start-S2SOwnerErrorFile $State $event $cuts[3]
            }
        }
        if($null -ne $Deliver) {
            Invoke-S2SOwnerRecoveryStep $State 'deliver failure receipt' $cuts[3] {
                param($s,$cut); & $Deliver $s $s.EmergencyCuts
            } 'delivery'
        }
        Restore-S2SOwnerSources $State $budget
        Publish-S2SProcessLedger $State $cuts[3]
        Receive-S2SDiskEvents $State $cuts[3]
        Receive-S2SOwnerWrites $State $cuts[3]
        # Start both summaries before waiting on either destination. Further file
        # errors are independent named events on a healthy peer, never recursive.
        Start-S2SOwnerErrorFile $State $primary $cuts[3] '' $true $true
        $handlesClosed=$false
        do {
            Publish-S2SProcessLedger $State $cuts[3]
            Receive-S2SDiskEvents $State $cuts[3]
            Receive-S2SOwnerWrites $State $cuts[3]
            $pending=@($State.Writes | Where-Object {-not $_.settled}).Count -gt 0
            if(-not $pending -and -not $budget.Pending -and ($null -eq $State.Stderr -or $State.Stderr.Retired)){
                if(-not $handlesClosed) {
                    $handlesClosed=$true
                    try {if($null -ne $State.Handles){$State.Handles.Dispose()}}catch{
                        $ev=New-S2SOwnerError $State 'fallback' 'dispose Handles' $_ $primary.id
                        Start-S2SOwnerErrorFile $State $ev $cuts[3]
                    }
                }
                Receive-S2SDiskEvents $State $cuts[3]
                if(@($State.Writes | Where-Object {-not $_.settled}).Count -eq 0){break}
            }
            if([S2SOwnerCloseout.Clock]::Now -ge $cuts[3]){break}
            [Threading.Thread]::Sleep(1)
        } while($true)
        if(-not $handlesClosed -and $null -ne $State.Handles){
            try{$State.Handles.Dispose()}catch{$null=New-S2SOwnerError $State 'fallback' 'dispose Handles' $_ $primary.id}
        }
        foreach($w in $State.Writes.ToArray()){
            if(-not $w.settled){
                $w.job.Cancel()
                $er=[Management.Automation.ErrorRecord]::new([TimeoutException]::new('Publication was not witnessed by the original cutoff.'),'OwnerDeliveryDeadline',[Management.Automation.ErrorCategory]::OperationTimeout,$null)
                $null=New-S2SOwnerError $State 'file' ('observe '+$w.path) $er $w.parent
                $w.settled=$true
            }
        }
        if($other){throw $first}
        if($null -ne $carried.error){throw $carried.error}
        throw
    }
}
function Invoke-S2SOwnerCloseout($State,[scriptblock]$Work,[scriptblock]$Emergency,[scriptblock]$Deliver,[scriptblock]$Publish) {
    $before=[S2SOwnerCloseout.OwnerBudget]::Enter($State.Budget)
    try { Invoke-S2SOwnerBody $State $Work $Emergency $Deliver $Publish }
    finally { $null=[S2SOwnerCloseout.OwnerBudget]::Enter($before) }
}

"""


def powershell_source() -> str:
    """Return the PS 5.1/7 binding to embed *in the process owning the duplicates*."""
    return (
        "if ('S2SOwnerCloseout.Handles' -as [type]) { throw 'Owner bindings already loaded.' }\n"
        "Add-Type -ErrorAction Stop -TypeDefinition @'\n"
        + _KERNEL
        + "\n'@\n"
        + _OWNER_FUNCTIONS
    )
