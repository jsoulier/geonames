#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
#include <chrono>
#include <cstdio>
#include <string>
#include <vector>

#include "geonames.hpp"

int main(int argc, char** argv)
{
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
#endif
    std::string pattern;
    for (int i = 1; i < argc; i++)
    {
        if (!pattern.empty())
        {
            pattern += ' ';
        }
        pattern += argv[i];
    }
    if (pattern.empty())
    {
        std::fprintf(stderr, "usage: %s <pattern>\n", argv[0]);
        return 1;
    }
#ifdef _WIN32
    std::wstring widePattern(pattern.size(), L'\0');
    widePattern.resize(MultiByteToWideChar(CP_ACP, 0, pattern.data(), pattern.size(), widePattern.data(), widePattern.size()));
    pattern.resize(widePattern.size() * 3);
    pattern.resize(WideCharToMultiByte(CP_UTF8, 0, widePattern.data(), widePattern.size(), pattern.data(), pattern.size(), nullptr, nullptr));
#endif
    const std::chrono::steady_clock::time_point start = std::chrono::steady_clock::now();
    const std::vector<GeoNames> results = GeoNamesQuery(pattern).get();
    const std::chrono::duration<double, std::milli> elapsed = std::chrono::steady_clock::now() - start;
    for (const GeoNames& result : results)
    {
        std::printf("Found \"%s\" at %f,%f\n", result.GetString().c_str(), result.Latitude, result.Longitude);
    }
    std::printf("%zu result(s) in %.3f ms\n", results.size(), elapsed.count());
    return results.empty();
}
