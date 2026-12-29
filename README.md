# GeoNames

GeoNames is a lightweight, offline, city search library for C++ applications.
It loads [GeoNames](https://geonames.org) into a ~4 MB in-memory table and supports fuzzy finding (e.g. "ottw" finds Ottawa, "vancuo" finds Vancouver, "montré" finds Montreal).
The average query takes ~8 ms on my machine and runs asynchronously.

### Example

```c++
#include <geonames.hpp>

#include <cstdio>
#include <future>
#include <vector>

int main()
{
    std::future<std::vector<GeoNames>> future = GeoNamesQuery("new york");
    for (const GeoNames& result : future.get())
    {
        std::printf("Found \"%s\" at %f,%f\n", result.Location.c_str(), result.Latitude, result.Longitude);
    }
    return 0;
}
```

```
>>> Found "New York, New York, United States" at 40.714272,-74.005966
>>> Found "Brooklyn, Kings, New York, United States" at 40.650101,-73.949577
>>> Found "Borough of Queens, Queens County, New York, United States" at 40.681492,-73.836517
>>> Found "Manhattan, New York County, New York, United States" at 40.783428,-73.966248
>>> Found "The Bronx, Bronx County, New York, United States" at 40.849850,-73.866409
>>> Found "Staten Island, Richmond County, New York, United States" at 40.562328,-74.139862
>>> Found "Buffalo, Erie, New York, United States" at 42.886452,-78.878372
>>> Found "Upper West Side, New York County, New York, United States" at 40.787048,-73.975418
```

### CMake

Add the following to your `CMakeLists.txt`:

```cmake
add_subdirectory(<path>)
target_link_libraries(<name> PRIVATE geonames::geonames)
```

### Generation

Run `generate.py` to download [GeoNames](https://geonames.org) and rebuild the tables

### License

The tables are modified versions of [GeoNames](https://www.geonames.org) licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
