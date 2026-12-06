using System;

namespace Game15.Core
{
    /// <summary>Small deterministic PRNG (PCG-XSH-RR 32). All world/asset generation uses this, never UnityEngine.Random.</summary>
    public struct Pcg32
    {
        ulong _state, _inc;

        public Pcg32(ulong seed, ulong stream = 1)
        {
            _state = 0; _inc = (stream << 1) | 1UL;
            NextUInt(); _state += seed; NextUInt();
        }

        public uint NextUInt()
        {
            ulong old = _state;
            _state = unchecked(old * 6364136223846793005UL + _inc);
            uint xorshifted = (uint)(((old >> 18) ^ old) >> 27);
            int rot = (int)(old >> 59);
            return (xorshifted >> rot) | (xorshifted << ((-rot) & 31));
        }

        /// <summary>[0,1)</summary>
        public float NextFloat() => (NextUInt() >> 8) * (1f / (1 << 24));
        public float Range(float min, float max) => min + (max - min) * NextFloat();
        /// <summary>[min,max)</summary>
        public int Range(int min, int max) => min + (int)(((ulong)NextUInt() * (ulong)(max - min)) >> 32);

        /// <summary>Derive an independent stream from a string key (e.g. an asset or region ID).</summary>
        public static Pcg32 ForKey(ulong seed, string key)
        {
            ulong h = 1469598103934665603UL;
            foreach (char c in key) { h ^= c; h = unchecked(h * 1099511628211UL); }
            return new Pcg32(seed, h);
        }
    }
}
