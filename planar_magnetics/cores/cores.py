import math
import uuid
from planar_magnetics.materials import Ferrite, N96
from planar_magnetics.geometry import (
    Arc,
    Point,
    Polygon,
    TWO_PI,
    PI_OVER_TWO,
)


def calculate_core_extension(area: float, radius: float, opening_width: float) -> float:
    """Calculate the required core extension to have the same area as the center-post

    Args:
        area (float): The total required area of the outer legs
        radius (float): The radius of the edge of the outer legs

    Returns:
        float: The required extension
    """
    pass


class Core:
    """A magnetic core object

    Args:
        centerpost_radius: The centerpost radius in mm
        window_width: The winding window width in mm
        window_height: The winding window height in mm
        opening_width: The core termination opening widths in mm
        gap: The core cap in mm

    Attributes:
        centerpost_area: The area of the centerpost in square mm
        volume: The core volume in cubic mm
    """

    def __init__(
        self,
        centerpost_radius: float,
        window_width: float,
        window_height: float,
        opening_width: float = None,
        gap: float = 0,
    ):

        self.centerpost_radius = centerpost_radius
        self.window_width = window_width
        self.window_height = window_height

        # if the user does not specify a opening width for terminations, just use the window width
        if opening_width is None:
            self.opening_width = window_width
        else:
            self.opening_width = opening_width

        self.gap = gap

        # calculate core dimensions
        self.outerpost_radius = centerpost_radius + window_width

        # calculate the centerpost area
        self.centerpost_area = math.pi * self.centerpost_radius**2

        # calculate the start angle first outer post cutout leg
        start_angle = math.asin((self.opening_width / 2) / self.outerpost_radius)

        # calculate the end angle of the first outer post cutout leg
        end_angle = math.pi / 2 - start_angle

        # create polygons for the outer post cutouts
        extension = calculate_core_extension(
            area=self.centerpost_area,
            radius=self.outerpost_radius,
            opening_width=self.opening_width,
        )

        # Calculate the plate thickness so that the plate mating surface has the same area as the
        # centerpost area
        self.plate_thickness = self.centerpost_area / (
            2 * self.centerpost_radius * math.pi
        )

        self.width = 2 * (self.outerpost_radius * math.cos(start_angle) + extension)
        self.height = self.window_height + 2 * self.plate_thickness

    def get_coreloss(
        self, B: float, f: float, ferrite: Ferrite = N96, temperature: float = 25
    ):
        """Calculate the coreloss using steinmetz parameters"""
        pass

    def to_parts(
        self,
        freecad_path: str = "C:/Program Files/FreeCAD 0.19/bin",
        tol: float = 0.1,
        spacer_thickness: float = 0.0,
    ):

        # try and import the FreeCAD python extension
        try:
            import sys

            sys.path.append(freecad_path)
            import FreeCAD as cad
        except Exception:
            raise ImportError("You must have FeeCAD installed")
        import Part

        # create the center piece
        circle = Part.makeCircle(self.centerpost_radius)
        wire = Part.Wire(circle)
        disk = Part.Face(wire)
        centerpost = disk.extrude(cad.Vector(0, 0, self.window_height / 2))
        to_gap = self.centerpost_radius + self.window_width / 2 - self.gap / 2
        circle = Part.makeCircle(to_gap, cad.Vector(0, 0, self.window_height / 2))
        wire = Part.Wire(circle)
        disk = Part.Face(wire)
        topplate = disk.extrude(cad.Vector(0, 0, self.plate_thickness))
        centerpiece = centerpost.fuse(topplate)

        # create the top plate
        square = Part.makePlane(
            self.width,
            self.width,
            cad.Vector(
                -self.width / 2,
                -self.width / 2,
                self.window_height / 2,
            ),
        )
        circle = Part.makeCircle(
            to_gap + self.gap, cad.Vector(0, 0, self.window_height / 2)
        )
        wire = Part.Wire(circle)
        disk = Part.Face(wire)
        topplate_face = square.cut(disk)
        topplate = topplate_face.extrude(cad.Vector(0, 0, self.plate_thickness))

        # create the legs
        opening_left_to_right = Part.makePlane(
            self.width,
            self.opening_width,
            cad.Vector(
                -self.width / 2,
                -self.opening_width / 2,
                self.window_height / 2,
            ),
        )
        opening_front_to_back = Part.makePlane(
            self.opening_width,
            self.width,
            cad.Vector(
                -self.opening_width / 2,
                -self.width / 2,
                self.window_height / 2,
            ),
        )
        circle = Part.makeCircle(
            self.outerpost_radius,
            cad.Vector(0, 0, self.window_height / 2),
        )
        wire = Part.Wire(circle)
        disk = Part.Face(wire)
        leg_face = square.cut(disk)
        legs_face = leg_face.cut(opening_left_to_right)
        legs_face = legs_face.cut(opening_front_to_back)
        legs = legs_face.extrude(cad.Vector(0, 0, -self.window_height / 2))

        # fuse the legs to the top plate
        topplate = topplate.fuse(legs)

        # create the spacer
        if spacer_thickness > 0:
            circle = Part.makeCircle(
                self.outerpost_radius - tol,
                cad.Vector(0, 0, self.window_height / 2),
            )
            wire = Part.Wire(circle)
            disk = Part.Face(wire)
            circle = Part.makeCircle(
                self.centerpost_radius + tol,
                cad.Vector(0, 0, self.window_height / 2),
            )
            wire = Part.Wire(circle)
            cutout = Part.Face(wire)
            washer = disk.cut(cutout)
            spacer = washer.extrude(cad.Vector(0, 0, -spacer_thickness))
            circle = Part.makeCircle(
                to_gap + self.gap - tol,
                cad.Vector(0, 0, self.window_height / 2),
            )
            wire = Part.Wire(circle)
            disk = Part.Face(wire)
            circle = Part.makeCircle(
                to_gap + tol, cad.Vector(0, 0, self.window_height / 2)
            )
            wire = Part.Wire(circle)
            cutout = Part.Face(wire)
            washer = disk.cut(cutout)
            gap_spacer = washer.extrude(cad.Vector(0, 0, self.plate_thickness))
            spacer = spacer.fuse(gap_spacer)
        else:
            spacer = None

        if not self.gap:
            core = centerpiece.fuse(topplate)
            core = core.removeSplitter()
            if spacer is not None:
                return {"core": core, "spacer": spacer}
            else:
                return {"core": core}
        else:
            topplate = topplate.removeSplitter()
            centerpiece = centerpiece.removeSplitter()
            if spacer is not None:
                return {
                    "core center": centerpiece,
                    "core outer": topplate,
                    "spacer": spacer,
                }
            else:
                return {
                    "core center": centerpiece,
                    "core outer": topplate,
                }

    def to_step(
        self,
        name: str,
        spacer_thickness: float = 0.0,
        tol: float = 0.1,
        freecad_path: str = "C:/Program Files/FreeCAD 0.19/bin",
    ):

        # try and import the FreeCAD python extension
        try:
            import sys

            sys.path.append(freecad_path)
            import FreeCAD as cad
        except Exception:
            raise ImportError("You must have FeeCAD installed")
        import Part

        parts = list(self.to_parts(freecad_path, tol, spacer_thickness).values())
        top = Part.makeCompound(parts)
        bottom = top.copy()

        bottom = top.rotated(cad.Vector(0, 0, 0), cad.Vector(1, 0, 0), 180)
        core = Part.makeCompound([top, bottom])

        core.exportStep(name)

    def create_pcb_cutouts(self, center: Point = Point(0, 0), clearance: float = 0.5):
        """Generate cutout polygons"""

        # calculate the radius of the outer post cutouts
        outer_cutout_radius = self.outerpost_radius - clearance

        # calculate the start angle first outer post cutout leg
        start_angle = math.asin(
            (self.opening_width / 2 - clearance) / outer_cutout_radius
        )

        # calculate the end angle of the first outer post cutout leg
        end_angle = math.pi / 2 - start_angle

        # TODO: This could be a circle if it was supported
        centerpost = Polygon(
            [Arc(center, self.centerpost_radius + clearance, -math.pi, math.pi)],
            "Edge.Cuts",
            0.1,
            "none",
        )

        cutout_extension = (
            self.width / 2 + clearance - outer_cutout_radius * math.cos(start_angle)
        )

        # calculate the arcs
        arc = Arc(center, outer_cutout_radius, start_angle, end_angle)
        corner1 = arc.end + Point(0, cutout_extension)
        corner3 = arc.start + Point(cutout_extension, 0)
        corner2 = Point(corner3.x, corner1.y)
        leg1 = Polygon([arc, corner1, corner2, corner3], "Edge.Cuts", 0.1, "none")

        start_angle += math.pi / 2
        end_angle += math.pi / 2
        arc = Arc(center, outer_cutout_radius, start_angle, end_angle)
        corner1 = arc.end + Point(-cutout_extension, 0)
        corner3 = arc.start + Point(0, cutout_extension)
        corner2 = Point(corner1.x, corner3.y)
        leg2 = Polygon([arc, corner1, corner2, corner3], "Edge.Cuts", 0.1, "none")

        start_angle += math.pi / 2
        end_angle += math.pi / 2
        arc = Arc(center, outer_cutout_radius, start_angle, end_angle)
        corner1 = arc.end + Point(0, -cutout_extension)
        corner3 = arc.start + Point(-cutout_extension, 0)
        corner2 = Point(corner3.x, corner1.y)
        leg3 = Polygon([arc, corner1, corner2, corner3], "Edge.Cuts", 0.1, "none")

        start_angle += math.pi / 2
        end_angle += math.pi / 2
        arc = Arc(center, outer_cutout_radius, start_angle, end_angle)
        corner1 = arc.end + Point(cutout_extension, 0)
        corner3 = arc.start + Point(0, -cutout_extension)
        corner2 = Point(corner1.x, corner2.y)
        leg4 = Polygon([arc, corner1, corner2, corner3], "Edge.Cuts", 0.1, "none")

        cutouts = [centerpost, leg1, leg2, leg3, leg4]

        return cutouts


if __name__ == "__main__":

    core = Core(8.6, 6, 6, 3, 0.5)
    core.to_step("core.step")
