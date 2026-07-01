# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTIBILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.

bl_info = {
    "name": "K-Tools: Outliner & Viewport Assistant",
    "author": "Robert Kezives <kezives3D@gmail.com>",
    "description": "Unified viewport management, collection isolation, custom grouping, and coloring suite",
    "blender": (4, 2, 0),
    "version": (1, 0, 0),
    "location": "View3D > N-panel > K-Tools",
    "category": "3D View",
}

from . import auto_load

auto_load.init()


def register():
    auto_load.register()


def unregister():
    auto_load.unregister()
