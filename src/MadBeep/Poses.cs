using Meitou.Data.Characters;
using Meitou.Data.Fcs;
using Meitou.Modding;

namespace MadBeep;

/// <summary>
/// The riders' poses, shared by the vehicles' seats (<c>SeatDefinition.Clip</c>): still clips in the mod's own skeleton files, one a sex
/// (art/build_poses.py), linked to every person's body. The seated ones rest on a cushion 4.5 over the seat's point, the back 0.42 behind
/// it: a seat's point stands that far before its backrest.
/// </summary>
static class Poses
{
    /// <summary>
    /// A rider leaning back with the legs forward, the hands on the thighs: every seat's that has nothing to hold.
    /// </summary>
    public const string Sit = "madbeep sit";

    /// <summary>
    /// As <see cref="Sit"/> in a low seat (a car's: the floor 2.5 over the seat's point), the legs stretched forward.
    /// </summary>
    public const string SitLow = "madbeep sit low";

    /// <summary>
    /// As <see cref="Sit"/> with the feet drawn back (under the cushion) and the hands in the lap: a seat with something close before it
    /// (the next row's seat, a console).
    /// </summary>
    public const string SitTucked = "madbeep sit tucked";

    /// <summary>
    /// As <see cref="SitTucked"/> in a low seat.
    /// </summary>
    public const string SitLowTucked = "madbeep sit low tucked";

    /// <summary>
    /// As <see cref="Sit"/>, the hands on a steering wheel at the place art/build_poses.py gives (<c>WHEEL</c>).
    /// </summary>
    public const string Drive = "madbeep drive";

    /// <summary>
    /// As <see cref="Drive"/> in a low seat.
    /// </summary>
    public const string DriveLow = "madbeep drive low";

    /// <summary>
    /// The Foxhound's rider over its tank, the hands on its grips and the feet on its pegs.
    /// </summary>
    public const string Handlebars = "madbeep handlebars";

    /// <summary>
    /// On the floor with the legs straight ahead (the Kayak's paddler); the hips 1 over the seat's point.
    /// </summary>
    public const string Kayak = "madbeep kayak";

    const string FileId = "madbeep-poses", Stock = "sitting chair";

    /// <summary>
    /// The ANIMATION_FILE naming the two skeleton files, and an ANIMATION record for each pose: a copy of the stock chair's (its layer, flags
    /// and the rest) playing the pose's clip.
    /// </summary>
    public static void AddRecords(ModDataContext context)
    {
        var file = context.Add(FileId, FcsRecordType.AnimationFile, "MadBeep poses");
        file.Filenames["male animation"] = "madbeep_poses_male.skeleton";
        file.Filenames["female animation"] = "madbeep_poses_female.skeleton";

        var chair = context.Data.OfType(FcsRecordType.Animation).FirstOrDefault(r => r.BaseName == Stock && !r.GetBool("disabled"))
            ?? throw new InvalidOperationException($"The game's '{Stock}' ANIMATION record is missing.");
        foreach (var pose in new[] { Sit, SitLow, SitTucked, SitLowTucked, Drive, DriveLow, Handlebars, Kayak })
        {
            var record = context.Add("madbeep-pose-" + pose.Replace(' ', '-'), FcsRecordType.Animation, pose);
            foreach (var (k, v) in chair.Bools) record.Bools[k] = v;
            foreach (var (k, v) in chair.Ints) record.Ints[k] = v;
            foreach (var (k, v) in chair.Floats) record.Floats[k] = v;
            foreach (var (k, v) in chair.Strings) record.Strings[k] = v;
            record.Strings["anim name"] = pose;
        }
    }

    /// <summary>
    /// Links the poses' file to every race of people, the ones other mods' data phases add too (the late pass). An animal's race (one an
    /// ANIMAL_CHARACTER names) is left out: its skeleton is another.
    /// </summary>
    public static void LinkRaces(ModDataContext context)
    {
        var animals = context.Data.OfType(FcsRecordType.AnimalCharacter).Select(CharacterAppearance.AnimalRaceId).OfType<string>()
            .ToHashSet(StringComparer.Ordinal);
        foreach (var race in context.Data.OfType(FcsRecordType.Race).Where(r => !animals.Contains(r.StringId)))
        {
            if (race.GetReferences("animation files").Any(r => r.TargetStringId == FileId)) continue;
            var edit = context.Edit(race.StringId);
            if (!edit.References.TryGetValue("animation files", out var list)) edit.References["animation files"] = list = [];
            list.Add(new FcsReference(FileId, 0, 0, 0));
        }
    }
}
