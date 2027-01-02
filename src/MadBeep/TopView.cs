using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// A vehicle's picture from above (<c>madbeep_&lt;vehicle&gt;_top.png</c>) in its window, and where its slots and their boxes lie on it.
/// </summary>
/// <param name="Width">How much of the vehicle's space the picture covers across, centred on its origin (units), as its build script prints it
/// (<c>--picture</c>).</param>
/// <param name="Length">As much along the vehicle.</param>
/// <param name="Height">How tall it is drawn (layout pixels, <see cref="VehicleDefinition.PictureSize"/>: the pictures are all taller than wide): as tall
/// as the framework's doll room (660 x 500 with a margin of 10), or as its columns of boxes (<see cref="Beside"/>) at their widest leave room for between
/// them.</param>
/// <param name="Gap">The gap between it and a column of boxes beside it (layout pixels). A box grows about its middle to what the vehicle's longest slot name
/// needs in the player's language, up to 207 (the Spanish "Depósito de combustible"): the usual gap leaves it that room, so that no box covers the
/// picture. Less than none puts the boxes on the picture.</param>
sealed record TopView(float Width, float Length, float Height, float Gap = 38)
{
    /// <summary>
    /// The least width of the framework's slot box in the vehicle window (layout pixels).
    /// </summary>
    const float BoxWidth = 140;

    /// <summary>
    /// Where the point <paramref name="x"/> across and <paramref name="z"/> forward of the vehicle lies on its picture: a slot's place there, over the
    /// thing it stands for.
    /// </summary>
    public Vector2 At(float x, float z) => VehicleDefinition.OnPicture(new Vector2(Width, Length), x, z);

    /// <summary>
    /// A slot's box in the column on <paramref name="side"/> of the picture (1 its left, -1 its right, as x goes), its middle (where its leader line
    /// points) level with the point <paramref name="z"/> forward.
    /// </summary>
    public Vector2 Beside(int side, float z) => At(side * (Width / 2 + (Gap + BoxWidth / 2) * (Length / Height)), z);
}
