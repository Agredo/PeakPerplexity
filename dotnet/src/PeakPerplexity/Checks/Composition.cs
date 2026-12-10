using System.Globalization;
using System.Text.RegularExpressions;

namespace PeakPerplexity.Checks;

/// <summary>
/// Elemental composition of a compound as far as the library checks need it: monoisotopic mass of the neutral atoms
/// (so that adduct "M" of a permanent cation gives the cation's m/z), average weight, formal charge, number of
/// Cl + Br atoms and of heavy atoms, and the count of each element. Read from a formula, an InChI or a SMILES,
/// without a cheminformatics toolkit. Mirrors formula_mass, structure_mass and element_counts in
/// scripts/review_list.py (which use RDKit).
/// </summary>
public sealed record Composition(double Mass, double AverageWeight, int Charge, int Halogens, int HeavyAtoms)
{
    /// <summary>Number of atoms per element (hydrogen included); null for isotope-labelled structures.</summary>
    public IReadOnlyDictionary<string, int>? Atoms { get; init; }

    private static readonly Regex FormulaCharge = new(@"([+-])(\d*)$", RegexOptions.Compiled);
    private static readonly Regex FormulaBody = new(@"^([A-Z][a-z]?\d*)+$", RegexOptions.Compiled);
    private static readonly Regex FormulaTerm = new(@"([A-Z][a-z]?)(\d*)", RegexOptions.Compiled);
    private static readonly HashSet<string> Missing = new(StringComparer.OrdinalIgnoreCase) { "", "n/a", "na", "none", "nan", "-" };

    /// <summary>A molecular formula such as C6H12O6, C5H14NO+ or [C15H23N6O5S]+; null if it cannot be read.</summary>
    public static Composition? FromFormula(string? formula)
    {
        if (string.IsNullOrWhiteSpace(formula)) return null;
        var f = formula.Trim();
        var charge = 0;
        var m = FormulaCharge.Match(f);
        if (m.Success)
        {
            charge = (m.Groups[1].Value == "+" ? 1 : -1) * (m.Groups[2].Value.Length > 0 ? int.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture) : 1);
            f = f[..m.Index];
        }
        f = f.Trim().Trim('[', ']');
        return Count(f) is { } c ? c with { Charge = charge } : null;
    }

    /// <summary>Counts the atoms of a plain formula (no charge, no brackets).</summary>
    internal static Composition? Count(string f, int multiplier = 1)
    {
        if (f.Length == 0 || !FormulaBody.IsMatch(f)) return null;
        double mass = 0, avg = 0;
        int halo = 0, heavy = 0;
        var atoms = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (Match t in FormulaTerm.Matches(f))
        {
            var el = t.Groups[1].Value;
            var n = t.Groups[2].Value.Length > 0 ? int.Parse(t.Groups[2].Value, CultureInfo.InvariantCulture) : 1;
            if (!Elements.Monoisotopic.TryGetValue(el, out var mono)) return null;
            mass += mono * n;
            avg += Elements.AverageWeight.GetValueOrDefault(el) * n;
            if (el is "Cl" or "Br") halo += n;
            if (el != "H") heavy += n;
            atoms[el] = atoms.GetValueOrDefault(el) + n * multiplier;
        }
        return new Composition(mass * multiplier, avg * multiplier, 0, halo * multiplier, heavy * multiplier) { Atoms = atoms };
    }

    /// <summary>The structure from InChI, otherwise from SMILES (largest component only); null if neither can be read.</summary>
    public static Composition? FromStructure(string? smiles, string? inchi) =>
        FromInchi(inchi) ?? FromSmiles(smiles);

    /// <summary>
    /// Reads the formula, charge (/q), proton (/p) and isotope (/i) layers of a standard InChI, for the largest
    /// component. Null if it cannot be read.
    /// </summary>
    public static Composition? FromInchi(string? inchi)
    {
        if (string.IsNullOrWhiteSpace(inchi) || Missing.Contains(inchi.Trim())) return null;
        var s = inchi.Trim();
        if (!s.StartsWith("InChI=", StringComparison.Ordinal)) return null;
        var layers = s.Split('/');
        if (layers.Length < 2) return null;
        // components, with multipliers expanded ("2C2H3O2.Cu" is three components), as the charge layer counts them
        var parts = new List<string>();
        foreach (var part in layers[1].Split('.'))
        {
            var p = Regex.Match(part, @"^(\d*)(.*)$");
            var times = p.Groups[1].Value.Length > 0 ? int.Parse(p.Groups[1].Value, CultureInfo.InvariantCulture) : 1;
            for (var t = 0; t < times; t++) parts.Add(p.Groups[2].Value);
        }
        Composition? best = null;
        var bestIndex = -1;
        for (var i = 0; i < parts.Count; i++)
        {
            var c = Count(parts[i]);
            if (c is null) return null;
            if (best is null || c.HeavyAtoms > best.HeavyAtoms) { best = c; bestIndex = i; }
        }
        if (best is null) return null;
        var q = layers.Skip(2).FirstOrDefault(l => l.StartsWith('q'));
        if (q is not null)
        {
            var charges = ExpandCharges(q[1..]);
            if (bestIndex < charges.Count && charges[bestIndex] is { } qc) best = best with { Charge = qc };
        }
        // protons added or removed (/p): with one component they belong to it. In salts and complexes the InChI
        // removes them from neutral components that have hydrogen and a heteroatom (HCl -> Cl-, acetylacetone -> acac-,
        // a disodium phosphate loses both), taking turns; water keeps its protons.
        var pl = layers.Skip(2).FirstOrDefault(l => l.StartsWith('p'));
        if (pl is not null && int.TryParse(pl[1..], NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out var protons))
        {
            var change = 0;
            if (parts.Count == 1) change = protons;
            else if (protons < 0)
            {
                var charges = q is null ? new List<int?>() : ExpandCharges(q[1..]);
                var takers = Enumerable.Range(0, parts.Count)
                    .Where(i => (i < charges.Count ? charges[i] ?? 0 : 0) == 0 && parts[i] != "H2O"
                                && HasHydrogenAndHeteroatom(parts[i]))
                    .ToList();
                for (var k = 0; k < -protons && takers.Count > 0; k++)
                    if (takers[k % takers.Count] == bestIndex) change--;
            }
            if (change != 0)
                best = best with
                {
                    Mass = best.Mass + change * Elements.Monoisotopic["H"],
                    AverageWeight = best.AverageWeight + change * Elements.AverageWeight["H"],
                    Charge = best.Charge + change,
                    Atoms = WithHydrogens(best.Atoms, change),
                };
        }
        // isotopes (/i): deuterium and tritium counts and mass shifts of the largest component
        var iso = layers.Skip(2).FirstOrDefault(l => l.StartsWith('i'));
        if (iso is not null)
        {
            var segments = iso[1..].Split(';');
            var segment = parts.Count == 1 ? segments[0] : bestIndex < segments.Length ? segments[bestIndex] : "";
            var shift = IsotopeShift(segment, parts[bestIndex]);
            if (shift is null) return null;
            // exchangeable deuterium or tritium ("/i/hD", "/i/hD2T") in the sublayer after /i
            var after = layers.SkipWhile(l => !l.StartsWith('i')).Skip(1).FirstOrDefault();
            if (after is not null && after.StartsWith('h'))
            {
                var hm = Regex.Match(after, @"^h(?:D(\d*))?(?:T(\d*))?$");
                if (!hm.Success) return null;
                var dMass = Elements.Isotope[("H", 2)] - Elements.Monoisotopic["H"];
                var tMass = Elements.Isotope[("H", 3)] - Elements.Monoisotopic["H"];
                if (hm.Groups[1].Success) shift += (hm.Groups[1].Value.Length > 0 ? int.Parse(hm.Groups[1].Value, CultureInfo.InvariantCulture) : 1) * dMass;
                if (hm.Groups[2].Success) shift += (hm.Groups[2].Value.Length > 0 ? int.Parse(hm.Groups[2].Value, CultureInfo.InvariantCulture) : 1) * tMass;
            }
            best = best with { Mass = best.Mass + shift.Value, Atoms = null };
        }
        return best;
    }

    private static Dictionary<string, int>? WithHydrogens(IReadOnlyDictionary<string, int>? atoms, int change)
    {
        if (atoms is null) return null;
        var d = new Dictionary<string, int>(atoms, StringComparer.Ordinal);
        var h = d.GetValueOrDefault("H") + change;
        if (h < 0) return null;
        if (h == 0) d.Remove("H"); else d["H"] = h;
        return d;
    }

    private static bool HasHydrogenAndHeteroatom(string formula)
    {
        var els = FormulaTerm.Matches(formula).Select(m => m.Groups[1].Value).ToList();
        return els.Contains("H") && els.Any(e => e is not ("C" or "H"));
    }

    /// <summary>
    /// Mass change from an InChI isotope segment such as "1D3,2D3" (three deuterium atoms on atoms 1 and 2) or
    /// "5+1" (atom 5 one mass unit heavier, e.g. 13C). Atoms are numbered in the order of the formula, hydrogen left
    /// out. Null if the segment cannot be read.
    /// </summary>
    private static double? IsotopeShift(string segment, string formula)
    {
        var atoms = new List<string>();
        foreach (Match t in FormulaTerm.Matches(formula))
        {
            if (t.Groups[1].Value == "H") continue;
            var n = t.Groups[2].Value.Length > 0 ? int.Parse(t.Groups[2].Value, CultureInfo.InvariantCulture) : 1;
            for (var k = 0; k < n; k++) atoms.Add(t.Groups[1].Value);
        }
        double shift = 0;
        var dMass = Elements.Isotope[("H", 2)] - Elements.Monoisotopic["H"];
        var tMass = Elements.Isotope[("H", 3)] - Elements.Monoisotopic["H"];
        foreach (var item in segment.Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            var m = Regex.Match(item, @"^(\d+)([+-]\d+)?(?:H(\d*))?(?:D(\d*))?(?:T(\d*))?$");
            if (!m.Success) return null;
            var atom = int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture);
            if (atom < 1 || atom > atoms.Count) return null;
            if (m.Groups[2].Success)
            {
                var el = atoms[atom - 1];
                var nominal = (int)Math.Round(Elements.Monoisotopic[el]) + int.Parse(m.Groups[2].Value, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture);
                if (!Elements.Isotope.TryGetValue((el, nominal), out var mass)) return null;
                shift += mass - Elements.Monoisotopic[el];
            }
            if (m.Groups[4].Success) shift += (m.Groups[4].Value.Length > 0 ? int.Parse(m.Groups[4].Value, CultureInfo.InvariantCulture) : 1) * dMass;
            if (m.Groups[5].Success) shift += (m.Groups[5].Value.Length > 0 ? int.Parse(m.Groups[5].Value, CultureInfo.InvariantCulture) : 1) * tMass;
        }
        return shift;
    }

    private static List<int?> ExpandCharges(string layer)
    {
        var list = new List<int?>();
        foreach (var item in layer.Split(';'))
        {
            var times = 1;
            var v = item;
            var star = item.IndexOf('*');
            if (star > 0 && int.TryParse(item[..star], NumberStyles.None, CultureInfo.InvariantCulture, out var n)) { times = n; v = item[(star + 1)..]; }
            int? val = int.TryParse(v, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out var x) ? x : v.Length == 0 ? 0 : null;
            for (var t = 0; t < times; t++) list.Add(val);
        }
        return list;
    }

    /// <summary>Reads a SMILES string (largest component only); null if it cannot be read.</summary>
    public static Composition? FromSmiles(string? smiles)
    {
        if (string.IsNullOrWhiteSpace(smiles) || Missing.Contains(smiles.Trim())) return null;
        return SmilesParser.Parse(smiles.Trim().Split((char[]?)null, 2, StringSplitOptions.RemoveEmptyEntries)[0]);
    }
}

/// <summary>
/// A small SMILES reader that counts atoms and implicit hydrogens (default valences of the organic subset;
/// aromatic atoms take one valence for the ring), enough for exact masses. Not a full SMILES implementation:
/// it does not check aromaticity or stereochemistry.
/// </summary>
internal static class SmilesParser
{
    private sealed class Atom
    {
        public string Element = "";
        public bool Aromatic;
        public bool Bracket;
        public int Isotope;
        public int ExplicitH;
        public int Charge;
        public double BondSum;
        public int AromaticBonds;
    }

    private static readonly Dictionary<string, int[]> Valences = new()
    {
        ["B"] = new[] { 3 }, ["C"] = new[] { 4 }, ["N"] = new[] { 3, 5 }, ["O"] = new[] { 2 }, ["P"] = new[] { 3, 5 },
        ["S"] = new[] { 2, 4, 6 }, ["F"] = new[] { 1 }, ["Cl"] = new[] { 1 }, ["Br"] = new[] { 1 }, ["I"] = new[] { 1 },
    };

    private static readonly Regex BracketAtom = new(
        @"^\[(\d+)?([A-Z][a-z]?|se|as|te|[bcnops])(@(?:@|TH[12]|AL[12]|SP[123]|TB\d{1,2}|OH\d{1,2})?)?(H\d*)?((?:\+\d+|-\d+|\++|-+))?(:\d+)?\]",
        RegexOptions.Compiled);

    public static Composition? Parse(string smiles)
    {
        List<Atom> atoms = new();
        List<int> parent = new();
        int Find(int k) => Root(parent, k);
        void Union(int a, int b) { a = Find(a); b = Find(b); if (a != b) parent[b] = a; }

        var stack = new Stack<int>();
        var rings = new Dictionary<int, (int Atom, char Bond)>();
        var prev = -1;
        var bond = '\0';
        var i = 0;

        void Connect(int a, int b, char sym)
        {
            var aromatic = sym == ':' || (sym == '\0' && atoms[a].Aromatic && atoms[b].Aromatic);
            var order = sym switch { '=' => 2.0, '#' => 3.0, '$' => 4.0, _ => 1.0 };
            foreach (var x in new[] { a, b })
            {
                if (aromatic) atoms[x].AromaticBonds++;
                atoms[x].BondSum += aromatic ? 1.0 : order;
            }
            Union(a, b);
        }

        int AddAtom(Atom atom)
        {
            atoms.Add(atom);
            parent.Add(atoms.Count - 1);
            var idx = atoms.Count - 1;
            if (prev >= 0) Connect(prev, idx, bond);
            bond = '\0';
            prev = idx;
            return idx;
        }

        while (i < smiles.Length)
        {
            var c = smiles[i];
            if (c == '[')
            {
                var m = BracketAtom.Match(smiles[i..]);
                if (!m.Success) return null;
                var sym = m.Groups[2].Value;
                var aromatic = char.IsLower(sym[0]);
                var el = aromatic ? char.ToUpperInvariant(sym[0]) + sym[1..] : sym;
                var h = m.Groups[4].Value;
                var ch = m.Groups[5].Value;
                var charge = ch.Length == 0 ? 0
                    : ch.Length > 1 && char.IsDigit(ch[1]) ? (ch[0] == '+' ? 1 : -1) * int.Parse(ch[1..], CultureInfo.InvariantCulture)
                    : (ch[0] == '+' ? 1 : -1) * ch.Length;
                AddAtom(new Atom
                {
                    Element = el, Aromatic = aromatic, Bracket = true,
                    Isotope = m.Groups[1].Value.Length > 0 ? int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture) : 0,
                    ExplicitH = h.Length == 0 ? 0 : h.Length == 1 ? 1 : int.Parse(h[1..], CultureInfo.InvariantCulture),
                    Charge = charge,
                });
                i += m.Length;
                continue;
            }
            if (c is 'B' or 'C' && i + 1 < smiles.Length && smiles[i + 1] == (c == 'B' ? 'r' : 'l'))
            {
                AddAtom(new Atom { Element = c == 'B' ? "Br" : "Cl" });
                i += 2;
                continue;
            }
            if ("BCNOPSFI".Contains(c)) { AddAtom(new Atom { Element = c.ToString() }); i++; continue; }
            if ("bcnops".Contains(c)) { AddAtom(new Atom { Element = char.ToUpperInvariant(c).ToString(), Aromatic = true }); i++; continue; }
            if (c is '-' or '=' or '#' or '$' or ':' or '/' or '\\') { bond = c is '/' or '\\' ? '-' : c; i++; continue; }
            if (c == '(') { if (prev < 0) return null; stack.Push(prev); i++; continue; }
            if (c == ')') { if (stack.Count == 0) return null; prev = stack.Pop(); i++; continue; }
            if (c == '.') { prev = -1; bond = '\0'; i++; continue; }
            if (char.IsDigit(c) || c == '%')
            {
                int num;
                if (c == '%')
                {
                    if (i + 2 >= smiles.Length || !char.IsDigit(smiles[i + 1]) || !char.IsDigit(smiles[i + 2])) return null;
                    num = int.Parse(smiles.AsSpan(i + 1, 2), CultureInfo.InvariantCulture);
                    i += 3;
                }
                else { num = c - '0'; i++; }
                if (prev < 0) return null;
                if (rings.Remove(num, out var open))
                    Connect(open.Atom, prev, bond != '\0' ? bond : open.Bond);
                else
                    rings[num] = (prev, bond);
                bond = '\0';
                continue;
            }
            return null; // '*', unknown symbols, reaction SMILES ...
        }
        if (rings.Count > 0 || atoms.Count == 0) return null;

        var comps = new Dictionary<int, (double Mass, double Avg, int Charge, int Halo, int Heavy, int First)>();
        var counts = new Dictionary<int, Dictionary<string, int>?>();
        for (var k = 0; k < atoms.Count; k++)
        {
            var a = atoms[k];
            if (!Elements.Monoisotopic.TryGetValue(a.Element, out var mono)) return null;
            double mass;
            if (a.Isotope > 0)
            {
                if (!Elements.Isotope.TryGetValue((a.Element, a.Isotope), out mass)) return null;
            }
            else mass = mono;
            var hs = a.Bracket ? a.ExplicitH : ImplicitH(a);
            mass += hs * Elements.Monoisotopic["H"];
            var avg = Elements.AverageWeight.GetValueOrDefault(a.Element) + hs * Elements.AverageWeight["H"];
            var root = Find(k);
            var cur = comps.GetValueOrDefault(root, (0, 0, 0, 0, 0, k));
            comps[root] = (cur.Mass + mass, cur.Avg + avg, cur.Charge + a.Charge,
                cur.Halo + (a.Element is "Cl" or "Br" ? 1 : 0), cur.Heavy + (a.Element == "H" ? 0 : 1), cur.First);
            if (!counts.TryGetValue(root, out var cnt)) counts[root] = cnt = new Dictionary<string, int>(StringComparer.Ordinal);
            if (cnt is null) continue;
            if (a.Isotope > 0) { counts[root] = null; continue; } // isotope-labelled: no element counts
            cnt[a.Element] = cnt.GetValueOrDefault(a.Element) + 1;
            if (hs > 0) cnt["H"] = cnt.GetValueOrDefault("H") + hs;
        }
        var bestRoot = comps.OrderByDescending(kv => kv.Value.Heavy).ThenBy(kv => kv.Value.First).First().Key;
        var best = comps[bestRoot];
        return new Composition(best.Mass, best.Avg, best.Charge, best.Halo, best.Heavy) { Atoms = counts.GetValueOrDefault(bestRoot) };
    }

    private static int Root(List<int> parent, int k)
    {
        while (parent[k] != k)
        {
            parent[k] = parent[parent[k]];
            k = parent[k];
        }
        return k;
    }

    private static int ImplicitH(Atom a)
    {
        if (!Valences.TryGetValue(a.Element, out var vals)) return 0;
        var used = (int)Math.Round(a.BondSum) + (a.Aromatic ? 1 : 0);
        if (a.Aromatic) return Math.Max(0, vals[0] - used);
        foreach (var v in vals)
            if (v >= used) return v - used;
        return 0;
    }
}
