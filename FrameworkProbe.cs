using System;using Microsoft.Win32;
class FrameworkProbe {
 static int Main(){var value=Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full","Release",0);int release=Convert.ToInt32(value);Console.WriteLine("MICROSOFT_FRAMEWORK_RELEASE="+release);return release>=461308?0:1;}
}
