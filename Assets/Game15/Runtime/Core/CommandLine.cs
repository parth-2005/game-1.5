using System;
using System.Collections.Generic;

namespace Game15.Core
{
    /// <summary>Parses "-g15-key value" and "-g15-flag" arguments.</summary>
    public sealed class CommandLine
    {
        readonly Dictionary<string, string> _args = new Dictionary<string, string>();

        public CommandLine(string[] argv)
        {
            for (int i = 0; i < argv.Length; i++)
            {
                if (!argv[i].StartsWith("-g15-", StringComparison.Ordinal)) continue;
                string key = argv[i].Substring(5);
                string val = "true";
                if (i + 1 < argv.Length && !argv[i + 1].StartsWith("-", StringComparison.Ordinal)) val = argv[++i];
                _args[key] = val;
            }
        }

        public bool Has(string key) => _args.ContainsKey(key);
        public string Get(string key, string def = null) => _args.TryGetValue(key, out var v) ? v : def;
        public int GetInt(string key, int def) => int.TryParse(Get(key), out var v) ? v : def;
        public float GetFloat(string key, float def) =>
            float.TryParse(Get(key), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var v) ? v : def;
    }
}
