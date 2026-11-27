// Preview scene for tools/build.py: renders an exported STL (so the
// pictures show exactly the mesh you download), with the device as a
// see-through box when device_size is set. Not meant to be opened by hand.
stl_file = "";
part_color = "#d9773a";
device_size = [0, 0, 0];
device_at = [0, 0, 0];

color(part_color) import(stl_file, convexity = 6);
if (device_size[0] > 0)
    %translate(device_at) cube(device_size);
