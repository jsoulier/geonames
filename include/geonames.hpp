#pragma once

#include <future>
#include <string>
#include <string_view>
#include <vector>

struct GeoNames
{
    std::string GetString() const;

    std::string_view City;
    std::string_view County;
    std::string_view State;
    std::string_view Country;
    float Latitude;
    float Longitude;
};

std::future<std::vector<GeoNames>> GeoNamesQuery(std::string_view pattern, int maxResults = 8);