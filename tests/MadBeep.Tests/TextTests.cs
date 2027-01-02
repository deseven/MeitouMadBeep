using System.Text.RegularExpressions;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The texts a player reads are in the translations' template, and every language's catalogue has the template's texts: a missing one is shown in
/// English without a word. <c>tools/texts.py</c> collects them from the sources; here they come from the definitions as made, so that one the
/// script has no pattern for is found.
/// </summary>
public partial class TextTests
{
    static readonly string s_locale = Path.Combine(Fleet.ModFolder, "locale");

    [GeneratedRegex("""^msgid "(.+)"$""", RegexOptions.Multiline)]
    private static partial Regex Entries { get; }

    static HashSet<string> In(string file) => [.. Entries.Matches(File.ReadAllText(file)).Select(m => Regex.Unescape(m.Groups[1].Value))];

    [Fact]
    public void EveryTextIsInTheTranslationsTemplate()
    {
        var known = In(Path.Combine(s_locale, "MadBeep.pot"));
        var drawn = Fleet.Vehicles.SelectMany(Fleet.Fits).SelectMany(f => Fleet.Strings(f.Made)).Concat(Fleet.Parts.SelectMany(Fleet.Strings))
            .Where(s => s is (nameof(ComponentDetail), nameof(ComponentDetail.Label), _) or (nameof(ComponentDefinition), nameof(ComponentDefinition.Description), _)
                or (not nameof(VehicleTemplate), "Name", _)).Select(s => s.Text);
        var refused = Fleet.Vehicles.SelectMany(v => v.Slots).Concat(Fleet.Parts.SelectMany(p => p.Slots)).SelectMany(s => Fleet.Parts.Select(p => s.Refuses?.Invoke(p)))
            .Concat(Fleet.Parts.SelectMany(p => Fleet.Parts.Select(other => p.Refuses?.Invoke(other, [other]))));
        var ammunition = Ammunition.Items.SelectMany(a => new[] { a.Name, a.Text });
        Assert.Equal([], drawn.Concat(refused).Concat(ammunition).Concat(Fleet.Parts.Select(Components.Group)).Where(t => t is { Length: > 0 } && !known.Contains(t)).Distinct());
    }

    [Fact]
    public void EveryLanguageHasTheTemplatesTexts()
    {
        var known = In(Path.Combine(s_locale, "MadBeep.pot"));
        string[] languages = Directory.GetFiles(s_locale, "MadBeep.po", SearchOption.AllDirectories);
        Assert.NotEmpty(languages);
        Assert.All(languages, file => Assert.Equal([], known.Except(In(file))));
    }
}
