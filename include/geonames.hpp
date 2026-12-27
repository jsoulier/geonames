#pragma once

#include <future>
#include <string>
#include <string_view>
#include <vector>

struct GeoNames
{
    std::string Location;
    float Latitude;
    float Longitude;
};

std::future<std::vector<GeoNames>> GeoNamesQuery(const std::string_view pattern, int maxResults = 8);