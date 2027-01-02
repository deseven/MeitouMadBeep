using Meitou.Data;
using Meitou.Data.Characters;
using Meitou.Data.Fcs;
using Meitou.Modding;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The riders' poses, shared by the vehicles' seats (<c>SeatDefinition.Clip</c>): still clips in the mod's own skeleton files, one a sex
/// (art/poses/build_poses.py), linked to every person's body. The seated ones rest on a cushion 4.5 over the seat's point, the back 0.42 behind
/// it: a seat's point stands that far before its backrest. An animal whose body sits well on a seat has a riding clip
/// (<see cref="AnimalBodies"/>, <c>SeatDefinition.AnimalClip</c>) for all of them.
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
    /// As <see cref="Sit"/>, the hands on a steering wheel at the place art/poses/build_poses.py gives (<c>WHEEL</c>).
    /// </summary>
    public const string Drive = "madbeep drive";

    /// <summary>
    /// As <see cref="Drive"/> in a low seat.
    /// </summary>
    public const string DriveLow = "madbeep drive low";

    /// <summary>
    /// A motorcycle's rider over its tank, the hands on the grips and the feet on the steps, which every motorcycle has in the same places.
    /// </summary>
    public const string Handlebars = "madbeep handlebars";

    /// <summary>
    /// On the floor with the legs straight ahead (the Kayak's paddler); the hips 1 over the seat's point.
    /// </summary>
    public const string Kayak = "madbeep kayak";

    const string FileId = "madbeep-poses", Stock = "sitting chair";

    /// <summary>
    /// The animals' riding clip, its record and its name in their skeleton files (art/poses/build_animal_poses.py's <c>RIDE</c>).
    /// </summary>
    const string RideId = "madbeep-pose-ride", Ride = "madbeep ride";

    /// <summary>
    /// The bodies (the races' meshes) that have a riding clip, each in a file of its own (art/poses/build_animal_poses.py's <c>BODIES</c>): only those
    /// that look right on a seat at any age. A grown bull, garru, gorillo or raptor hides the seat however it sits, so they stand as they do.
    /// </summary>
    static readonly string[] AnimalBodies = ["dog", "goat"];

    /// <summary>
    /// The ANIMATION_FILE naming the two skeleton files, and an ANIMATION record for each pose: a copy of the stock chair's (its layer, flags
    /// and the rest) playing the pose's clip. For the animals an ANIMATION_FILE for each body and the one ANIMAL_ANIMATION they share.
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

        foreach (string body in AnimalBodies)
            context.Add(AnimalFileId(body), FcsRecordType.AnimationFile, $"MadBeep {body} poses").Filenames["male animation"] = $"madbeep_ride_{body}.skeleton";
        var ride = context.Add(RideId, FcsRecordType.AnimalAnimation, SeatDefinition.AnimalClip);
        ride.Strings["anim name"] = Ride;
        ride.Bools["loop"] = true;
        ride.Floats["play speed"] = 1;
    }

    static string AnimalFileId(string body) => $"{FileId}-{body}";

    /// <summary>
    /// Links the poses' files to the races, the ones other mods' data phases add too (the late pass): the people's to every race but the animals'
    /// (one an ANIMAL_CHARACTER names), whose skeletons are others, and an animal's to the races with its body; the animals of those races get
    /// the riding clip.
    /// </summary>
    public static void LinkRaces(ModDataContext context)
    {
        var animals = context.Data.OfType(FcsRecordType.AnimalCharacter).ToLookup(CharacterAppearance.AnimalRaceId);
        foreach (var race in context.Data.OfType(FcsRecordType.Race))
        {
            if (!animals.Contains(race.StringId)) Link(context, race, "animation files", FileId);
            else if (AnimalBody(race) is { } body)
            {
                Link(context, race, "animation files", AnimalFileId(body));
                foreach (var animal in animals[race.StringId]) Link(context, animal, "animations", RideId);
            }
        }
    }

    /// <summary>
    /// Which of <see cref="AnimalBodies"/> the animals of <paramref name="race"/> have, or null.
    /// </summary>
    static string? AnimalBody(GameRecord race) =>
        race.Filenames.TryGetValue("male mesh", out string? mesh)
            ? AnimalBodies.FirstOrDefault(b => mesh.Split('\\', '/')[^1].Equals(b + ".mesh", StringComparison.OrdinalIgnoreCase))
            : null;

    static void Link(ModDataContext context, GameRecord record, string list, string target)
    {
        if (record.GetReferences(list).Any(r => r.TargetStringId == target)) return;

        var edit = context.Edit(record.StringId);
        if (!edit.References.TryGetValue(list, out var references)) edit.References[list] = references = [];
        references.Add(new FcsReference(target, 0, 0, 0));
    }
}
