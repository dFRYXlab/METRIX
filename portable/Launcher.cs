using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;

namespace MetrixPortable
{
    /// <summary>
    /// Tiny native Windows launcher for the bundled METRIX Python runtime.
    /// It starts runtime\python.exe with application\workbench\portable_app.py,
    /// attaches the child to a Windows Job Object (kill-on-close) and waits.
    /// Closing this console window stops the local Workbench server cleanly.
    /// No installer, admin rights, external Python/Node, or internet is required.
    /// </summary>
    internal static class Program
    {
        private const uint JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000;
        private const int JobObjectExtendedLimitInformation = 9;

        [StructLayout(LayoutKind.Sequential)]
        private struct JOBOBJECT_BASIC_LIMIT_INFORMATION
        {
            public long PerProcessUserTimeLimit;
            public long PerJobUserTimeLimit;
            public uint LimitFlags;
            public UIntPtr MinimumWorkingSetSize;
            public UIntPtr MaximumWorkingSetSize;
            public uint ActiveProcessLimit;
            public UIntPtr Affinity;
            public uint PriorityClass;
            public uint SchedulingClass;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct IO_COUNTERS
        {
            public ulong ReadOperationCount;
            public ulong WriteOperationCount;
            public ulong OtherOperationCount;
            public ulong ReadTransferCount;
            public ulong WriteTransferCount;
            public ulong OtherTransferCount;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        {
            public JOBOBJECT_BASIC_LIMIT_INFORMATION BasicLimitInformation;
            public IO_COUNTERS IoInfo;
            public UIntPtr ProcessMemoryLimit;
            public UIntPtr JobMemoryLimit;
            public UIntPtr PeakProcessMemoryUsed;
            public UIntPtr PeakJobMemoryUsed;
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        private static extern IntPtr CreateJobObject(IntPtr lpJobAttributes, string lpName);

        [DllImport("kernel32.dll")]
        private static extern bool SetInformationJobObject(IntPtr hJob, int infoClass, ref JOBOBJECT_EXTENDED_LIMIT_INFORMATION info, uint length);

        [DllImport("kernel32.dll")]
        private static extern bool AssignProcessToJobObject(IntPtr hJob, IntPtr hProcess);

        [DllImport("kernel32.dll")]
        private static extern bool CloseHandle(IntPtr hObject);

        private static int Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            string root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
            string python = Path.Combine(root, "runtime", "python.exe");
            string script = Path.Combine(root, "application", "workbench", "portable_app.py");

            if (!File.Exists(python) || !File.Exists(script))
            {
                Console.WriteLine("[METRIX] STARTUP ERROR: portable files are missing or incomplete.");
                Console.WriteLine("Expected: " + python);
                Console.WriteLine("Expected: " + script);
                Console.WriteLine("Extract the complete METRIX-Windows-x64-Portable.zip into a normal folder and run METRIX.exe again.");
                Console.WriteLine("Press Enter to close...");
                Console.ReadLine();
                return 1;
            }

            string quotedScript = "\"" + script + "\"";
            foreach (string a in args)
            {
                if (a == "--port" || a == "--host" || a == "--no-browser" || a == "--refit" || a == "--no-cache")
                {
                    quotedScript += " " + a;
                }
                else
                {
                    quotedScript += " \"" + a.Replace("\"", "\\\"") + "\"";
                }
            }

            var psi = new ProcessStartInfo
            {
                FileName = python,
                Arguments = "-X utf8 " + quotedScript,
                WorkingDirectory = root,
                UseShellExecute = false,
                CreateNoWindow = false
            };
            psi.EnvironmentVariables["PYTHONUTF8"] = "1";
            psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            psi.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
            psi.EnvironmentVariables["METRIX_PORTABLE_ROOT"] = root;

            IntPtr job = CreateJobObject(IntPtr.Zero, null);
            if (job != IntPtr.Zero)
            {
                var info = new JOBOBJECT_EXTENDED_LIMIT_INFORMATION();
                info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
                uint len = (uint)Marshal.SizeOf(typeof(JOBOBJECT_EXTENDED_LIMIT_INFORMATION));
                SetInformationJobObject(job, JobObjectExtendedLimitInformation, ref info, len);
            }

            Process child;
            try
            {
                child = Process.Start(psi);
            }
            catch (Exception ex)
            {
                Console.WriteLine("[METRIX] STARTUP ERROR: could not start the bundled runtime: " + ex.Message);
                Console.WriteLine("Press Enter to close...");
                Console.ReadLine();
                if (job != IntPtr.Zero) CloseHandle(job);
                return 1;
            }

            if (child == null)
            {
                Console.WriteLine("[METRIX] STARTUP ERROR: the bundled runtime did not start.");
                if (job != IntPtr.Zero) CloseHandle(job);
                return 1;
            }

            if (job != IntPtr.Zero)
            {
                try { AssignProcessToJobObject(job, child.Handle); } catch { }
            }

            child.WaitForExit();
            int code = child.ExitCode;
            if (code != 0)
            {
                Console.WriteLine();
                Console.WriteLine("[METRIX] The Workbench exited with code " + code + ".");
                Console.WriteLine("Details were printed above. Press Enter to close...");
                try { Console.ReadLine(); } catch { }
            }
            if (job != IntPtr.Zero) CloseHandle(job);
            return code;
        }
    }
}
