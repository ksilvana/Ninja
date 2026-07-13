"""
entities.py

Shared game-engine support module used by Lollipop_Ninja.py.

What is implemented:
    - Axis-aligned bounding box (AABB) collision detection helpers
      (CollisionTest, PhysicsObject).
    - A generic movable/collidable game object wrapper (entity) built on
      top of PhysicsObject, including a "push" mechanic so one entity can
      shove other entities.
    - A simple frame-based sprite animation system (animation_sequence,
      animation) that supports multiple simultaneously-running instances
      of the same animation (e.g. many particles reusing one "smoke"
      animation) via per-instance state tracked by an integer key.

How it is implemented:
    - Collision uses pygame.Rect.colliderect against a list of plain
      [x, y, width, height] lists (so tile data doesn't need to be
      converted to Rect objects up front).
    - Movement is resolved on one axis at a time (x then y) so that
      diagonal movement into a corner correctly stops on the axis where
      the collision actually occurred, rather than stopping both axes.
    - Animations are pre-loaded into a single global image cache
      (animation_database) keyed by file path, so identical frames used
      by different animation instances are only loaded/converted once.
"""

import pygame
from pygame.locals import *

# physics
def CollisionTest(Object1,ObjectList):
    """
    Find every rectangle in ObjectList that overlaps Object1.

    What: Checks a moving rect (Object1, a pygame.Rect) against a list of
    candidate obstacles and returns only the ones it actually collides with.

    How: Each entry in ObjectList is a plain [x, y, width, height] sequence
    (not yet a pygame.Rect); it is converted into a pygame.Rect and tested
    with colliderect(). Matches are collected into CollisionList and
    returned as a list of pygame.Rect objects.
    """
    CollisionList = []
    for Object in ObjectList:
        ObjectRect = pygame.Rect(Object[0],Object[1],Object[2],Object[3])
        if ObjectRect.colliderect(Object1):
            CollisionList.append(ObjectRect)
    return CollisionList

class PhysicsObject(object):
    """
    A rectangle with position/size that can move and resolve collisions
    against a list of static solid rectangles ("platforms").

    What: Provides Move() for axis-separated collision-resolved movement,
    Draw() for a debug rectangle, and CollisionItem() to export this
    object's bounds in the plain-list format CollisionTest expects.

    How: Internally tracks position as float (self.x/self.y) for smooth
    sub-pixel movement, while self.rect (a pygame.Rect, integer-only)
    is kept in sync for collision testing and drawing.
    """
    
    def __init__(self,x,y,x_size,y_size):
        """
        What: Sets up the object's starting position/size and its backing
        pygame.Rect.

        How: Stores width/height directly, builds a pygame.Rect from the
        given x, y, x_size, y_size, and mirrors x/y into float attributes
        (self.x/self.y) used for precise movement.
        """
        self.width = x_size
        self.height = y_size
        self.rect = pygame.Rect(x,y,self.width,self.height)
        self.x = x
        self.y = y
        
    def Move(self,Movement,platforms):
        """
        What: Moves this object by [dx, dy] against a list of solid
        platforms, stopping it at any surface it collides with, and
        reports which sides (top/bottom/left/right) were hit.

        How: Movement is applied one axis at a time. The x movement is
        applied first, self.rect is updated, and CollisionTest checks for
        overlaps; on a hit the rect's left/right edge is snapped flush to
        the blocking platform depending on movement direction. The same
        process then repeats for the y movement (snapping top/bottom).
        Resolving axes separately (rather than together) prevents a
        diagonal collision from incorrectly blocking movement on the axis
        that wasn't actually obstructed. A collision_types dict is
        returned so the caller (e.g. to detect standing on the ground or
        touching a wall) knows exactly which sides were blocked.
        """
        self.x += Movement[0]
        self.rect.x = int(self.x)
        block_hit_list = CollisionTest(self.rect,platforms)
        collision_types = {'top':False,'bottom':False,'right':False,'left':False}
        for block in block_hit_list:
            if Movement[0] > 0:
                self.rect.right = block.left
                collision_types['right'] = True
            elif Movement[0] < 0:
                self.rect.left = block.right
                collision_types['left'] = True
            self.x = self.rect.x
        self.y += Movement[1]
        self.rect.y = int(self.y)
        block_hit_list = CollisionTest(self.rect,platforms)
        for block in block_hit_list:
            if Movement[1] > 0:
                self.rect.bottom = block.top
                collision_types['bottom'] = True
            elif Movement[1] < 0:
                self.rect.top = block.bottom
                collision_types['top'] = True
            self.change_y = 0
            self.y = self.rect.y
        return collision_types
            
    def Draw(self):
        """
        What: Debug helper that draws this object's bounding box.

        How: Draws a solid blue pygame rectangle at self.rect onto the
        module-level `screen` surface.
        """
        pygame.draw.rect(screen,(0,0,255),self.rect)
        
    def CollisionItem(self):
        """
        What: Exports this object's bounds in the plain-list format used
        elsewhere as a "solid" collider (e.g. by CollisionTest/Move).

        How: Returns [x, y, width, height] built from self.rect and the
        stored width/height.
        """
        CollisionInfo = [self.rect.x,self.rect.y,self.width,self.height]
        return CollisionInfo

# main entity class
global entity_ID
entity_ID = 0

class entity(object):
    """
    High-level game object (e.g. the ninja, bombs treated as entities)
    that wraps a PhysicsObject and adds a unique ID and a "push" mechanic.

    What: Provides positioning, resizing, collision-resolved movement
    (delegating to PhysicsObject), and the ability to shove chains of
    other entities out of the way when moving into them.

    How: Each entity is auto-assigned a unique, ever-incrementing ID from
    the module-level `entity_ID` counter so entities can be told apart
    (e.g. to exclude "self" when computing pushes). All physics/collision
    work is delegated to an internal PhysicsObject instance (self.obj).
    """
    
    def __init__(self,x,y,x_size,y_size):
        """
        What: Creates the entity at (x, y) with size (x_size, y_size) and
        assigns it a unique ID.

        How: Reads and increments the module-level entity_ID counter,
        stores position/size, and constructs the backing PhysicsObject
        that will actually handle movement and collision.
        """
        global entity_ID
        self.ID = entity_ID
        entity_ID += 1
        self.x = x
        self.y = y
        self.x_size = x_size
        self.y_size = y_size
        self.obj = PhysicsObject(self.x,self.y,self.x_size,self.y_size)

    def set_pos(self,x,y):
        """
        What: Teleports the entity to a new position (no collision check).

        How: Directly overwrites self.x/self.y and the backing rect's x/y.
        """
        self.x = x
        self.y = y
        self.obj.rect.x = x
        self.obj.rect.y = y

    def set_size(self,x,y):
        """
        What: Changes the entity's collision size.

        How: Directly overwrites self.x_size/self.y_size and the backing
        rect's width/height.
        """
        self.x_size = x
        self.y_size = y
        self.obj.rect.width = x
        self.obj.rect.height = y

    def move(self,movement,collisions):
        """
        What: Moves the entity by [dx, dy], resolving collisions against
        static solids, and keeps the entity's x/y in sync afterward.

        How: Delegates to self.obj.Move (collisions are a list of objects
        in [x, y, x_size, y_size] format), then copies the resulting
        (possibly-clamped) position back from self.obj into self.x/self.y,
        and returns the collision_types feedback dict from PhysicsObject.
        """
        collision_feedback = self.obj.Move(movement,collisions) # collisions are a list of objects in [x,y,x_size,y_size] format
        self.x = self.obj.x
        self.y = self.obj.y
        return collision_feedback

    def push(self,movement,collisions,objects): # other objects must be entities
        """
        What: Moves this entity by `movement`, and if doing so would run
        it into any of the given `objects` (other entities), pushes those
        objects out of the way first (which may itself cascade into
        further pushes), before finally moving this entity.

        How:
        1. Builds one combined obstacle list `new_list` containing both
           the static solids (`collisions`, tagged 'solid') and the other
           pushable entities (`objects`, tagged 'obj', tracked with a
           reference to the entity object and its ID).
        2. Computes `testR`, a rect for where this entity would end up
           after `movement`, and checks it against every 'obj' entry.
        3. For any overlapping object, computes how far this entity would
           overlap it on each axis (dist_x/dist_y) and derives
           power_x/power_y: the leftover movement that must be transferred
           to that object to push it clear. If there's no movement on an
           axis, that axis's push power is forced to zero.
        4. Recursively calls push() on the colliding object with a copy of
           the object list minus itself (spec_list), so chains of stacked
           objects can be shoved in sequence, and updates that object's
           tracked position afterward.
        5. Finally calls self.move() with the augmented obstacle list so
           this entity's own motion respects both solids and (now shifted)
           objects, and returns the underlying PhysicsObject.
        """
        new_list = []
        new_list = []
        for collision in collisions:
            new_list.append([collision[0],collision[1],collision[2],collision[3],'solid'])
        obj_list = []
        for obj in objects:
            new_list.append([obj.obj.rect.x,obj.obj.rect.y,obj.obj.rect.width,obj.obj.rect.height,'obj',obj,obj.ID])
            obj_list.append([obj.obj.rect.x,obj.obj.rect.y,obj.obj.rect.width,obj.obj.rect.height,'obj',obj,obj.ID])
        testR = pygame.Rect(self.x+movement[0],self.y+movement[1],self.x_size,self.y_size)
        for obj in new_list:
            if obj[4] == 'obj':
                objR = pygame.Rect(obj[0],obj[1],obj[2],obj[3])
                if testR.colliderect(objR):
                    dist_x = obj[0]-self.x
                    if dist_x > 0:
                        dist_x -= self.x_size
                    elif dist_x < 0:
                        dist_x += obj[5].x_size
                    power_x = movement[0]-dist_x
                    dist_y = obj[1]-self.y
                    if dist_y > 0:
                        dist_y -= self.y_size
                    elif dist_y < 0:
                        dist_y += obj[5].y_size
                    power_y = movement[1]-dist_y
                    if movement[0] == 0:
                        power_x = 0
                    if movement[1] == 0:
                        power_y = 0
                    spec_list = objects.copy()
                    for item in spec_list:
                        if item.ID == obj[6]:
                            spec_list.remove(item)
                    obj[5] = obj[5].push([power_x,power_y],collisions,spec_list)
                    obj[0] = obj[5].rect.x
                    obj[1] = obj[5].rect.y
        self.move(movement,new_list)
        return self.obj

    def update_animation(self,anim,key):
        """
        What: Keeps a running animation instance positioned on this entity.

        How: Forwards this entity's current x/y into the given animation's
        move() method for the specified instance key.
        """
        anim.move(key,self.x,self.y)

# animation stuff
global animation_database
animation_database = {}

# a sequence looks like [[0,1],[1,1],[2,1],[3,1],[4,2]]
# the first numbers are the image name(as integer), while the second number shows the duration of it in the sequence
def animation_sequence(sequence,base_path,colorkey=(255,255,255),transparency=255):
    """
    What: Loads the individual frame images for an animation and expands
    them into a flat, frame-by-frame playback list according to each
    frame's requested duration.

    How: `sequence` is a list like [[0,1],[1,1],[2,1],[3,1],[4,2]] where
    each pair is [image_index, duration]. For each pair, the image file
    base_path + str(image_index) + '.png' is loaded once, given a
    colorkey (for transparency) and alpha value, and cached in the global
    animation_database keyed by its path (so repeated use across
    animation instances doesn't reload/reconvert the image). The image's
    path is then appended to `result` `duration` times, so result is a
    simple ordered list of image keys representing one full play-through
    of the animation, ready to be indexed frame-by-frame.
    """
    global animation_database
    result = []
    for frame in sequence:
        image_id = base_path + str(frame[0])
        image = pygame.image.load(image_id + '.png').convert()
        image.set_colorkey(colorkey)
        image.set_alpha(transparency)
        animation_database[image_id] = image.copy()
        for i in range(frame[1]):
            result.append(image_id)
    return result

# attributes so far are: continuous and loop
# continuous - pauses on last frame in animation
# loop - goes to the beginning after the last frame
# if neither of those are present, then the animation deletes itself
class animation(object):
    """
    Represents one reusable animation "definition" (a loaded frame
    sequence plus playback rules) that can drive many independent,
    simultaneously-playing instances, each tracked by an integer key.

    What: Supports three end-of-sequence behaviors via `attributes`:
    'continuous' (freeze on the last frame), 'loop' (restart from frame
    0), or neither (the instance deletes itself once finished).

    How: self.sequence is the flattened per-frame image-key list built by
    animation_sequence(). Each running instance is stored in
    self.active_animations, keyed by an incrementing integer handed out
    by start(), with value [x, y, current_frame_index, frame_override].
    This lets, e.g., dozens of particles share one 'smoke' animation
    object while each tracks its own position and frame independently.
    """

    def __init__(self,sequence,base_path,attributes=[],colorkey=(255,255,255),transparency=255):
        """
        What: Builds the animation definition and prepares empty instance
        tracking.

        How: Immediately loads/expands the frame sequence via
        animation_sequence(), stores the loop/continuous attributes, and
        initializes key_num (the next instance key to hand out) and
        active_animations (empty until start() is called).
        """
        self.sequence = animation_sequence(sequence,base_path,colorkey,transparency)
        self.attributes = attributes
        self.key_num = 0
        self.active_animations = {}

    def set_attributes(self,attributes):
        """What/How: Replaces the animation's end-of-sequence behavior
        list wholesale (e.g. ['loop'] or ['continuous'])."""
        self.attributes = attributes

    def remove_attributes(self,attributes):
        """What/How: Removes each attribute in the given list from
        self.attributes, if present, leaving others untouched."""
        for attribute in attributes:
            if attribute in self.attributes:
                self.attributes.remove(attribute)

    def add_attributes(self,attributes):
        """What/How: Appends each attribute in the given list onto
        self.attributes (no de-duplication)."""
        for attribute in attributes:
            self.attributes.append(attribute)

    def start(self,x,y):
        """
        What: Begins a new, independent playback instance of this
        animation at position (x, y) and returns a handle for it.

        How: Increments key_num to mint a fresh unique key, stores initial
        instance state [x, y, frame_index=0, frame_override=None] in
        active_animations under that key, and returns the key so the
        caller can reference this specific instance in play()/move()/
        stop()/etc.
        """
        self.key_num += 1
        self.active_animations[self.key_num] = [x,y,0,None]
        return self.key_num # returns a key for the current animation, it's used to handle it

    def play(self,key,surf,flip=False,show=True,offset=[0,0],transparency=255): # play both displays and handles the frame
        """
        What: Draws the current frame of the given animation instance to
        `surf` and advances that instance to its next frame, applying the
        loop/continuous/delete end-of-sequence behavior.

        How: Looks up the instance's state by `key`. If a frame override
        was set via next_image(), that overridden surface is blitted
        instead of the normal cached frame (and the override is cleared
        afterward so it only applies once); otherwise the frame is looked
        up in the global animation_database by the current sequence entry,
        optionally horizontally flipped, and blitted at
        (x + offset[0], y + offset[1]) after its alpha is set. The frame
        index is then incremented; if it runs past the end of the
        sequence, 'continuous' freezes it on the last frame, 'loop' resets
        it to 0, and otherwise the instance is deleted entirely from
        active_animations. Returns the (possibly wrapped/frozen) frame
        index.
        """
        global animation_database
        anim_read = self.active_animations[key]
        animation_database[self.sequence[anim_read[2]]].set_alpha(transparency)
        if anim_read[3] == None:
            if flip == False:
                surf.blit(animation_database[self.sequence[anim_read[2]]],(anim_read[0]+offset[0],anim_read[1]+offset[1]))
            else:
                surf.blit(pygame.transform.flip(animation_database[self.sequence[anim_read[2]]],True,False),(anim_read[0]+offset[0],anim_read[1]+offset[1]))
        else:
            if flip == False:
                surf.blit(anim_read[3],(anim_read[0]+offset[0],anim_read[1]+offset[1]))
            else:
                surf.blit(pygame.transform.flip(anim_read[3],True,False),(anim_read[0]+offset[0],anim_read[1]+offset[1]))
            self.active_animations[key][3] = None
        self.active_animations[key][2] += 1
        if self.active_animations[key][2] >= len(self.sequence):
            if 'continuous' in self.attributes:
                self.active_animations[key][2] -= 1
            elif 'loop' in self.attributes:
                self.active_animations[key][2] = 0
            else:
                del self.active_animations[key]
        return self.active_animations[key][2]

    def reset(self,key):
        """What/How: Rewinds the given instance back to frame 0 by
        directly setting its stored frame index to 0."""
        self.active_animations[key][2] = 0

    def stop(self,key):
        """What/How: Immediately ends an instance early by deleting its
        entry from active_animations (regardless of loop/continuous)."""
        del self.active_animations[key]

    def move(self,key,x,y):
        """What/How: Repositions a running instance by overwriting the
        stored x/y in its active_animations entry, without affecting its
        current frame."""
        self.active_animations[key][0] = x
        self.active_animations[key][1] = y

    # not using .copy() in the function when setting a var to the output will make the var the same as the change
    def next_image(self,key,update=None): # can be used to check the next image/change it
        """
        What: Peeks at (or overrides) the surface that will be drawn the
        next time play() runs for this instance.

        How: Stores `update` as a pending frame override on the instance
        (consumed and cleared by play() on its next call, per the comment
        above about not using .copy() so this mutation is visible through
        the shared list reference), and returns the surface currently
        cached in animation_database for the instance's current frame
        index in self.sequence.
        """
        self.active_animations[key][3] = update
        return animation_database[self.sequence[self.active_animations[key][2]]]
        

