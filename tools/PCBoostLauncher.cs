using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("PC Boost")]
[assembly: AssemblyDescription("PC Boost — Windows 10/11 Optimization & Hardware Suite Launcher")]
[assembly: AssemblyProduct("PC Boost")]
[assembly: AssemblyCompany("Mustafa Alhaj Mustafa (@mustafa.alhaj.mustafa)")]
[assembly: AssemblyVersion("1.0.1.0")]
[assembly: AssemblyFileVersion("1.0.1.0")]

internal static class PCBoostLauncher
{
    private static string QuoteArg(string arg)
    {
        if (string.IsNullOrEmpty(arg)) return "\"\"";
        bool needsQuotes = false;
        foreach (char c in arg)
        {
            if (char.IsWhiteSpace(c) || c == '"')
            {
                needsQuotes = true;
                break;
            }
        }
        if (!needsQuotes) return arg;
        var sb = new StringBuilder();
        sb.Append('"');
        int backslashes = 0;
        foreach (char c in arg)
        {
            if (c == '\\')
            {
                backslashes++;
            }
            else if (c == '"')
            {
                sb.Append('\\', backslashes * 2 + 1);
                sb.Append('"');
                backslashes = 0;
            }
            else
            {
                if (backslashes > 0)
                {
                    sb.Append('\\', backslashes);
                    backslashes = 0;
                }
                sb.Append(c);
            }
        }
        if (backslashes > 0) sb.Append('\\', backslashes * 2);
        sb.Append('"');
        return sb.ToString();
    }

    private static string FindPython(string baseDir)
    {
        string[] candidates =
        {
            Path.Combine(baseDir, "python", "pythonw.exe"),
            Path.Combine(baseDir, "python", "python.exe"),
        };
        foreach (string path in candidates)
        {
            if (File.Exists(path)) return path;
        }
        return "pythonw.exe";
    }

    [STAThread]
    private static int Main(string[] args)
    {
        try
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
            string mainPy = Path.Combine(baseDir, "main.py");
            if (!File.Exists(mainPy))
            {
                MessageBox.Show(
                    "Could not find main.py next to PCBoost.exe.\n" +
                    "Please extract the full PC Boost folder before running.\n\n" +
                    "تعذر العثور على main.py بجانب PCBoost.exe — يرجى فك ضغط كامل المجلد أولاً.",
                    "PC Boost",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 1;
            }

            string pyExe = FindPython(baseDir);
            var argList = new StringBuilder();
            argList.Append(QuoteArg(mainPy));
            foreach (string a in args)
            {
                argList.Append(' ');
                argList.Append(QuoteArg(a));
            }

            var psi = new ProcessStartInfo
            {
                FileName = pyExe,
                Arguments = argList.ToString(),
                WorkingDirectory = baseDir,
                UseShellExecute = false,
                CreateNoWindow = true,
            };
            psi.EnvironmentVariables["PYTHONUTF8"] = "1";
            psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";

            Process.Start(psi);
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                "Failed to launch PC Boost:\n" + ex.Message + "\n\n" +
                "Make sure the bundled 'python' folder is present next to PCBoost.exe.\n" +
                "تأكد من وجود مجلد python بجانب PCBoost.exe بعد فك الضغط.",
                "PC Boost",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return 1;
        }
    }
}
