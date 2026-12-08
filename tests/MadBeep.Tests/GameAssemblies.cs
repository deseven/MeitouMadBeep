using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;

namespace MadBeep.Tests;

/// <summary>
/// The engine's assemblies are references only (the game supplies them at run time), so the tests load them, and whatever they need in
/// turn, from the game's folder the build was made against.
/// </summary>
static class GameAssemblies
{
    [ModuleInitializer]
    internal static void Install()
    {
        string folder = typeof(GameAssemblies).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>().First(a => a.Key == "MeitouGameDir").Value!;
        AssemblyLoadContext.Default.Resolving += (context, name) =>
            Path.Combine(folder, name.Name + ".dll") is var path && File.Exists(path) ? context.LoadFromAssemblyPath(path) : null;
    }
}
