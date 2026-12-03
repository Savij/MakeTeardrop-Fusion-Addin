"""Make Teardrop: Fusion Python add-in."""
import math
import traceback
import adsk.core
import adsk.fusion
from .geometry import flip_angle, rotate_direction, tangent_points

APP = None
UI = None
HANDLERS = []
CMD_ID = 'org_teardrop_make_command'
CONTEXT_CMD_ID = 'org_teardrop_context_command'
CONTEXT_ENTITY = None
MENU_HANDLER = None
PANEL_ID = 'SketchCreatePanel'


def fail(message):
    raise RuntimeError(message)


def active_sketch():
    design = adsk.fusion.Design.cast(APP.activeProduct)
    sketch = adsk.fusion.Sketch.cast(design.activeEditObject) if design else None
    if not sketch:
        fail('Edit a sketch before running Make Teardrop.')
    return sketch


def circle_data(entity, sketch):
    circle = adsk.fusion.SketchCircle.cast(entity)
    if circle:
        if circle.parentSketch != sketch:
            fail('Select a circle in the active sketch.')
        if circle.isConstruction:
            fail('Select a normal, non-construction circle so it can form profiles.')
        p = circle.centerSketchPoint.geometry
        return p.x, p.y, circle.radius
    edge = adsk.fusion.BRepEdge.cast(entity)
    geom = adsk.core.Circle3D.cast(edge.geometry) if edge else None
    if not geom:
        fail('Select a full sketch circle or a full circular model edge.')
    # A circle must lie in the sketch plane, not merely project onto it.
    center = sketch.modelToSketchSpace(geom.center)
    normal = geom.normal
    sample = geom.center.copy()
    sample.translateBy(normal)
    n = sketch.modelToSketchSpace(sample)
    if abs(center.z) > 1e-5 or math.hypot(n.x-center.x, n.y-center.y) > 1e-5:
        fail('The circular edge must lie in the active sketch plane. Edit or create a sketch at that opening or recess depth.')
    return center.x, center.y, geom.radius


def direction(sketch):
    # Compare screen-up with both sketch basis vectors in model space.
    o = sketch.sketchToModelSpace(adsk.core.Point3D.create(0, 0, 0))
    x = sketch.sketchToModelSpace(adsk.core.Point3D.create(1, 0, 0))
    y = sketch.sketchToModelSpace(adsk.core.Point3D.create(0, 1, 0))
    up = APP.activeViewport.camera.upVector
    sx = (x.x-o.x)*up.x + (x.y-o.y)*up.y + (x.z-o.z)*up.z
    sy = (y.x-o.x)*up.x + (y.y-o.y)*up.y + (y.z-o.z)*up.z
    if max(abs(sx), abs(sy)) < 1e-8:
        return '+Y'
    if abs(sx) > abs(sy):
        return '+X' if sx > 0 else '-X'
    return '+Y' if sy > 0 else '-Y'


def vector(name):
    return {'+X': (1, 0), '-X': (-1, 0), '+Y': (0, 1), '-Y': (0, -1)}[name]


def selected(inputs):
    s = inputs.itemById('circle')
    return s.selection(0).entity if s.selectionCount else None


def check(inputs):
    sketch = active_sketch()
    entity = selected(inputs)
    if not entity:
        fail('Select a circle or circular edge.')
    cx, cy, radius = circle_data(entity, sketch)
    height = inputs.itemById('height').value
    if not math.isfinite(height) or height <= radius:
        fail('Peak height must be greater than the circle radius (%.6g cm).' % radius)
    if not math.isfinite(inputs.itemById('rotation').value):
        fail('Enter a finite rotation angle.')
    return sketch, entity, cx, cy, radius, height


def create(inputs, base_direction):
    sketch, entity, cx, cy, radius, h = check(inputs)
    circle = adsk.fusion.SketchCircle.cast(entity)
    if not circle:
        projected = sketch.project(entity)
        circles = [adsk.fusion.SketchCircle.cast(projected.item(i)) for i in range(projected.count)]
        circles = [c for c in circles if c]
        if len(circles) != 1:
            fail('The edge did not project as a single full circle.')
        circle = circles[0]
        if circle.isConstruction:
            circle.isConstruction = False
        p = circle.centerSketchPoint.geometry
        cx, cy, radius = p.x, p.y, circle.radius
    dx, dy = vector(base_direction)
    dx, dy = rotate_direction(dx, dy, inputs.itemById('rotation').value)
    ends = tangent_points(cx, cy, radius, h, dx, dy)
    lines = sketch.sketchCurves.sketchLines
    point = adsk.core.Point3D.create
    # Passing sketch points creates Fusion coincident relationships automatically.
    axis = lines.addByTwoPoints(circle.centerSketchPoint, point(cx + h*dx, cy + h*dy, 0))
    if not axis:
        fail('Could not create the construction line.')
    axis.isConstruction = True
    constraints = sketch.geometricConstraints
    # For exact right angles use the simple axis constraints. For other angles,
    # constrain an auxiliary horizontal radius and dimension the angle from it.
    if abs(dy) < 1e-10 or abs(dx) < 1e-10:
        axis_constraint = constraints.addHorizontal(axis) if abs(dy) < 1e-10 else constraints.addVertical(axis)
        if not axis_constraint:
            fail('Could not constrain the peak direction.')
    else:
        reference = lines.addByTwoPoints(circle.centerSketchPoint, point(cx + radius, cy, 0))
        if not reference:
            fail('Could not create the angle reference.')
        reference.isConstruction = True
        if not constraints.addHorizontal(reference) or not constraints.addCoincident(reference.endSketchPoint, circle):
            fail('Could not constrain the angle reference.')
        half_angle = math.atan2(dy, dx) / 2
        angle_dim = sketch.sketchDimensions.addAngularDimension(
            reference, axis,
            point(cx + radius * 1.5 * math.cos(half_angle),
                  cy + radius * 1.5 * math.sin(half_angle), 0))
        if not angle_dim:
            fail('Could not create the peak angle dimension.')
    dim = sketch.sketchDimensions.addDistanceDimension(
        axis.startSketchPoint, axis.endSketchPoint,
        adsk.fusion.DimensionOrientations.AlignedDimensionOrientation,
        point(cx + h*dx*0.5 - radius*dy*0.5, cy + h*dy*0.5 + radius*dx*0.5, 0))
    if not dim:
        fail('Could not create the peak height dimension.')
    for tx, ty in ends:
        line = lines.addByTwoPoints(axis.endSketchPoint, point(tx, ty, 0))
        if not line or not constraints.addCoincident(line.endSketchPoint, circle):
            fail('Could not attach a tangent endpoint to the circle.')
        if not constraints.addTangent(line, circle):
            fail('Fusion could not constrain a line tangent to the circle.')


class Created(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        global CONTEXT_ENTITY
        try:
            sketch = active_sketch()
            cmd = args.command
            ins = cmd.commandInputs
            sel = ins.addSelectionInput('circle', 'Circle or hole edge', 'Select a full circle in this sketch or a circular edge in its plane')
            sel.addSelectionFilter('SketchCircles')
            sel.addSelectionFilter('CircularEdges')
            sel.setSelectionLimits(1, 1)
            units = adsk.fusion.Design.cast(APP.activeProduct).unitsManager.defaultLengthUnits
            ins.addValueInput('height', 'Peak height above center', units, adsk.core.ValueInput.createByReal(1.0))
            initial = direction(sketch)
            ins.addValueInput('rotation', 'Peak rotation', 'deg', adsk.core.ValueInput.createByReal(0))
            flip_button = ins.addBoolValueInput('flip', 'Flip direction', False, '', False)
            flip_button.text = 'Flip direction'
            ins.addTextBoxCommandInput('help', '', 'Default direction is the sketch axis closest to screen up at command start. Preview shows the peak. A height below the 45° recommendation creates a shallower roof.', 3, True)
            for event, handler in ((cmd.inputChanged, Changed()), (cmd.validateInputs, Validate()), (cmd.executePreview, Preview(initial)), (cmd.execute, Execute(initial))):
                event.add(handler)
                HANDLERS.append(handler)
            if cmd.parentCommandDefinition.id == CONTEXT_CMD_ID:
                handler = ActivateSelection(CONTEXT_ENTITY)
                CONTEXT_ENTITY = None
                cmd.activate.add(handler)
                HANDLERS.append(handler)
        except:
            UI.messageBox('Make Teardrop could not start:\n' + traceback.format_exc())


class ActivateSelection(adsk.core.CommandEventHandler):
    def __init__(self, entity):
        super().__init__()
        self.entity = entity

    def notify(self, args):
        if not self.entity:
            return
        entity, self.entity = self.entity, None
        try:
            inputs = args.command.commandInputs
            selection = inputs.itemById('circle')
            if not selection.selectionCount:
                selection.addSelection(entity)
            chosen = selected(inputs)
            if chosen:
                _, _, radius = circle_data(chosen, active_sketch())
                inputs.itemById('height').value = radius * math.sqrt(2)
        except:
            # The selection can be invalidated; allow the user to select again.
            pass


class ContextMenu(adsk.core.MarkingMenuEventHandler):
    def notify(self, args):
        global CONTEXT_ENTITY
        CONTEXT_ENTITY = None
        try:
            sketch = active_sketch()
            entities = args.selectedEntities
            if len(entities) != 1:
                return
            entity = entities[0]
            circle_data(entity, sketch)
            definition = UI.commandDefinitions.itemById(CONTEXT_CMD_ID)
            if definition:
                args.linearMarkingMenu.controls.addCommand(definition)
                CONTEXT_ENTITY = entity
        except:
            # Only show the command for a usable selection in an active sketch.
            pass


class Changed(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            if args.input.id == 'flip':
                rotation = args.inputs.itemById('rotation')
                rotation.value = flip_angle(rotation.value)
            elif args.input.id == 'circle':
                inputs = args.inputs
                entity = selected(inputs)
                if entity:
                    _, _, r = circle_data(entity, active_sketch())
                    inputs.itemById('height').value = r * math.sqrt(2)
        except:
            pass  # Validation explains unsupported selections.


class Validate(adsk.core.ValidateInputsEventHandler):
    def notify(self, args):
        try:
            inputs = args.firingEvent.sender.commandInputs
            check(inputs)
            args.areInputsValid = True
        except Exception as exc:
            args.areInputsValid = False
            inputs.itemById('help').formattedText = '<p>%s</p>' % str(exc)


class Preview(adsk.core.CommandEventHandler):
    def __init__(self, base_direction):
        super().__init__()
        self.base_direction = base_direction

    def notify(self, args):
        try:
            create(args.command.commandInputs, self.base_direction)
            # Fusion rolls this transaction back on edits/cancel and reruns execute on OK.
            args.isValidResult = False
        except:
            # Failed previews are rolled back by Fusion; execute reports the error.
            args.isValidResult = False


class Execute(adsk.core.CommandEventHandler):
    def __init__(self, base_direction):
        super().__init__()
        self.base_direction = base_direction

    def notify(self, args):
        try:
            create(args.command.commandInputs, self.base_direction)
        except:
            args.executeFailed = True
            args.executeFailedMessage = 'Could not create teardrop. Check the selection, constraints and sketch plane.\n' + traceback.format_exc()


def run(context):
    global APP, UI, MENU_HANDLER
    APP = adsk.core.Application.get()
    UI = APP.userInterface
    try:
        defs = UI.commandDefinitions
        definition = defs.itemById(CMD_ID) or defs.addButtonDefinition(CMD_ID, 'Make Teardrop', 'Add a tangent teardrop to a sketch circle')
        handler = Created()
        definition.commandCreated.add(handler)
        HANDLERS.append(handler)
        context_definition = defs.itemById(CONTEXT_CMD_ID) or defs.addButtonDefinition(
            CONTEXT_CMD_ID, 'Make Teardrop', 'Create a teardrop around the selected circle or hole edge')
        context_handler = Created()
        context_definition.commandCreated.add(context_handler)
        HANDLERS.append(context_handler)
        menu_handler = ContextMenu()
        UI.markingMenuDisplaying.add(menu_handler)
        MENU_HANDLER = menu_handler
        HANDLERS.append(menu_handler)
        panel = UI.allToolbarPanels.itemById(PANEL_ID)
        if not panel:
            fail('Sketch Create panel was not found in this Fusion version.')
        if not panel.controls.itemById(CMD_ID):
            panel.controls.addCommand(definition)
    except:
        UI.messageBox('Make Teardrop failed to load:\n' + traceback.format_exc())


def stop(context):
    global CONTEXT_ENTITY, MENU_HANDLER
    try:
        if MENU_HANDLER:
            UI.markingMenuDisplaying.remove(MENU_HANDLER)
            MENU_HANDLER = None
        panel = UI.allToolbarPanels.itemById(PANEL_ID)
        control = panel.controls.itemById(CMD_ID) if panel else None
        if control:
            control.deleteMe()
        definition = UI.commandDefinitions.itemById(CMD_ID)
        if definition:
            definition.deleteMe()
        context_definition = UI.commandDefinitions.itemById(CONTEXT_CMD_ID)
        if context_definition:
            context_definition.deleteMe()
        CONTEXT_ENTITY = None
        HANDLERS.clear()
    except:
        UI.messageBox('Make Teardrop failed to stop:\n' + traceback.format_exc())



