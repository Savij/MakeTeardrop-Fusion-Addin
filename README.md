# Make Teardrop for Autodesk Fusion

**Version 0.5**

Make Teardrop adds tangent sketch geometry above a circular hole, creating a teardrop profile that can reduce unsupported overhangs in 3D-printed parts. You control the peak height and direction, then extrude the resulting profiles as a cut in Fusion.

## Features

- Works with full circles in the active sketch and circular hole edges in its plane, including edges created with Fusion's Hole tool.
- Suggests a 45° peak height of radius × √2 and lets you enter a smaller or larger height.
- Lets you flip the peak direction and rotate it by an angle in degrees.
- Creates editable sketch lines, construction geometry, constraints, and a height dimension. Non-axis-aligned peaks also have an angular dimension.
- Provides a preview and a right-click shortcut for a selected circle or hole edge.

The add-in creates sketch geometry only. It does not extrude the cut or check clearance to nearby edges and holes.

## Installation

1. Download or clone this repository.
2. In Fusion, open **Utilities > Add-Ins > Scripts and Add-Ins**, then select the **Add-Ins** tab.
3. Use the plus button at the top of the dialog to add the `MakeTeardrop` folder from this project, select it, and click **Run**. Enable **Run on Startup** if you want it available automatically.

The folder, Python file, and manifest must all be named `MakeTeardrop`. To remove the command from Fusion, stop the add-in from the same dialog.

## Usage

Start with the path that matches your hole:

- **Circle in a sketch:** Open the sketch containing the circle for editing. You can also draw a new circle in an active sketch.
- **Hole made with the Hole tool:** Create a new sketch on the face containing the hole opening. You do not need to draw a circle: select the hole's circular edge, and the add-in projects it into the new sketch.

Then, while editing the sketch:

1. Choose **Make Teardrop** from **Sketch > Create**. Alternatively, select the circle or circular edge, right-click it, and choose **Make Teardrop**. If the selection does not carry into the dialog, select it again there.
2. Check **Peak height above center**. The default is radius × √2, which produces a 45° roof. For example, for a 3.4 mm diameter circle, the recommended height is approximately 2.404 mm. The height must be greater than the circle radius. Selecting another circle resets the recommendation.
3. Check the preview and adjust the direction as needed. At 0°, the peak points along the sketch axis closest to screen-up when the command starts. Enter a **Peak rotation** in degrees relative to that starting direction. **Flip direction** rotates the peak by 180° and updates the displayed rotation; clicking it again returns to the original direction. Positive values rotate counterclockwise in sketch coordinates; this can appear clockwise when viewing the back of the sketch.
4. Confirm the command, finish the sketch, and select the circle and peak profiles for an extrude cut.

A lower valid peak can help when space is limited, but creates a shallower roof that may still require support. The add-in does not measure clearance; use the preview to judge it.

### Counterbored holes

Treat each opening separately. For the larger screw-head recess, create a sketch on the outer face and select its circular edge. For the smaller hole, create a separate sketch on the flat bottom of the recess (or I even use the back plane of the extruded solid body) and select the smaller circular edge. Create and extrude each teardrop to the desired depth manually. For the counterbore circle, you can do this also using the To Object selection in the extrude dialog to set the depth of the teardrop on the counterbore's flat bottom. I prefer a counterbore and the inner hole to BOTH get a teardrop so it 3d prints better. The teardrop on the counterbore helps the screw head seat better and the teardrop on the inner hole helps the screw fit better.

## Parametric behavior and limitations

The peak height is an editable driving dimension. It is not linked to the circle diameter, so it does not automatically maintain a 45° roof when the diameter changes. The tangent lines are constrained to the circle. For a non-axis-aligned peak, an additional horizontal construction radius and angular dimension control its direction; that dimension is measured from sketch +X and can differ from the rotation entered in the command.

If a later circle change makes its radius equal to or greater than the peak height, the tangent geometry has no valid solution. Increase the height before enlarging the circle, and inspect the sketch if Fusion reports a constraint error. When using a projected Hole-tool edge, verify the projection and teardrop after changing the source feature; update behavior depends on the projection and Fusion's constraint solver.

Only full circles in the active sketch plane are supported. Arcs, construction circles, and edges on offset parallel planes are not supported. If Fusion has already projected a hole edge into the sketch, select the existing sketch circle to avoid duplicate geometry. If a preview is absent or Fusion rejects the constraints, cancel and inspect the sketch before retrying.

When I have to change a circle, I just manually remove the elements added by this addin. They are one construction line from circle center, two solid lines forming the peak and any constraints, but the constraints should be removed automatically when the lines are deleted. Then I can change the circle and re-run the addin.

## Geometry checks

Run `python test_geometry.py` from the project root to check the tangent calculations, the 3.4 mm example, custom and invalid heights, and rotations. These checks do not run Fusion.

## API references

[Commands and preview](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Commands_UM.htm) · [Sketch.project](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Sketch_project.htm) · [Model-to-sketch coordinates](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Sketch_modelToSketchSpace.htm) · [Sketch constraints](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_GeometricConstraints.htm)
