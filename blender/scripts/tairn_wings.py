"""Fold and open Tairn's wings on the models that have wings that can open. Used by the shot scripts."""
import math

from mathutils import Matrix, Vector

# Directions (side, back, up) of the folded wing that was approved in SHOT 01, and bone lengths against the open wing
FOLDED = {"wing_arm": ((1.4, 3.2, 2.9), .73), "wing_fore": ((1.0, -3.1, 1.7), .83)}
FINGERS = [(1.3, 11.8, -4.6), (1.5, 10.8, -7.1), (1.0, 8.7, -8.6), (.1, 6.4, -8.6)]
LENGTH = [.70, .72, .72, .92]


def frame(direction, normal):
    y = Vector(direction).normalized()
    x = y.cross(Vector(normal)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def bones():
    """(bone, parent, side, folded direction, folded length), parents first."""
    for x, s in (("L", 1), ("R", -1)):
        jobs = [("wing_arm", "chest", *FOLDED["wing_arm"], 0), ("wing_fore", f"wing_arm.{x}", *FOLDED["wing_fore"], 0)]
        for i, arch in enumerate((.24, .20, .14, .08)):
            jobs += [(f"wing_finger_{i + 1}", f"wing_fore.{x}", FINGERS[i], LENGTH[i], arch),
                     (f"wing_tip_{i + 1}", f"wing_finger_{i + 1}.{x}", FINGERS[i], LENGTH[i], -arch)]
        for n, parent, d, k, arch in jobs:
            yield n, x, s, parent, Vector((s * d[0], d[1], d[2])).normalized() + Vector((0, 0, arch)), k


def set_wings(rig, openness, raised, full=0):
    """Pose both wings. openness(bone) 0 = folded as on the ridge, 1 = open. raised(bone) = degrees above level.

    full: 0 = folded wings as short as in SHOT 01, 1 = as long as the open wing."""
    whole = {}
    for n, x, s, parent, folded, k in bones():
        pb = rig.pose.bones[f"{n}.{x}"]
        b, o = pb.bone, openness(n)
        rest, along = b.matrix_local.to_3x3(), (b.tail_local - b.head_local).normalized()
        d = folded.normalized().lerp(along, o)                    # swings out sideways, never through his neck
        up = Vector((s, 0, .15)).lerp(Vector((0, 0, 1)), o)
        move = Matrix.Rotation(math.radians(-s * raised(n)), 3, "Y") @ frame(d, up) @ frame(along, (0, 0, 1)).inverted()
        whole[pb.name] = move
        before = whole.get(parent, Matrix.Identity(3))
        pb.rotation_mode = "QUATERNION"
        k += (1 - k) * full
        pb.rotation_quaternion = (rest.inverted() @ before.inverted() @ move @ rest).to_quaternion()
        k += (1 - k) * o
        pb.scale = (.5 + .5 * k, k, .5 + .5 * k)
