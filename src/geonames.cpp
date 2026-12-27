#include <rapidfuzz_amalgamated.hpp>

#include <algorithm>
#include <cctype>
#include <future>
#include <iterator>
#include <sstream>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "geonames.accents.generated.hpp"
#include "geonames.cities.generated.hpp"
#include "geonames.hpp"
#include "geonames.keywords.generated.hpp"

static std::vector<GeoNames> Query(const std::string& pattern, int maxResults)
{
    if (maxResults <= 0)
    {
        return {};
    }
    std::string_view accentedPattern = pattern;
    std::string nonAccentedPattern;
    while (!accentedPattern.empty())
    {
        const unsigned char c = accentedPattern.front();
        if (c >= 128)
        {
            const auto accent = std::ranges::find_if(kAccents, [&](const auto& accent)
            {
                return accentedPattern.starts_with(accent.Accent);
            });
            if (accent != std::end(kAccents))
            {
                nonAccentedPattern += accent->NoAccent;
                accentedPattern.remove_prefix(std::string_view(accent->Accent).size());
                continue;
            }
            nonAccentedPattern += static_cast<char>(c);
        }
        else if (std::isalnum(c))
        {
            nonAccentedPattern += static_cast<char>(std::tolower(c));
        }
        else
        {
            nonAccentedPattern += ' ';
        }
        accentedPattern.remove_prefix(1);
    }
    std::istringstream patternStream{nonAccentedPattern};
    const std::vector<std::string> patternKeywords{std::istream_iterator<std::string>{patternStream}, {}};
    if (patternKeywords.empty())
    {
        return {};
    }
    std::vector<std::pair<int, int>> matches;
    for (int i = 0; i < std::ssize(kCities); i++)
    {
        int typos = 0;
        for (const std::string& patternKeyword : patternKeywords)
        {
            const int maxTypos = patternKeyword.size() / 3;
            int minTypos = -1;
            std::string_view keywords = kKeywords[i];
            while (!keywords.empty())
            {
                const std::string_view keyword = keywords.substr(0, keywords.find(' '));
                keywords.remove_prefix(std::min(keyword.size() + 1, keywords.size()));
                if (keyword.starts_with(patternKeyword))
                {
                    minTypos = 0;
                    break;
                }
                if (keyword.front() != patternKeyword.front())
                {
                    continue;
                }
                for (const int size : {patternKeyword.size(), patternKeyword.size() + 1})
                {
                    const int distance = rapidfuzz::osa_distance(patternKeyword, keyword.substr(0, size), maxTypos);
                    if (distance <= maxTypos && (minTypos == -1 || distance < minTypos))
                    {
                        minTypos = distance;
                    }
                }
            }
            if (minTypos == -1)
            {
                typos = -1;
                break;
            }
            typos += minTypos;
        }
        if (typos != -1)
        {
            matches.emplace_back(typos, i);
        }
    }
    std::ranges::sort(matches);
    std::vector<GeoNames> results;
    for (int i = 0; i < std::min(int(matches.size()), maxResults); i++)
    {
        const auto& city = kCities[matches[i].second];
        results.emplace_back(city.Location, city.Latitude, city.Longitude);
    }
    return results;
}

std::future<std::vector<GeoNames>> GeoNamesQuery(const std::string_view pattern, int maxResults)
{
    return std::async(std::launch::async, Query, std::string{pattern}, maxResults);
}
