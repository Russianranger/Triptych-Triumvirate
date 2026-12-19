#pragma once

#include <algorithm>
#include <charconv>
#include <cstdint>
#include <limits>
#include <string>
#include <string_view>
#include <vector>

namespace Tasks {
	inline std::string_view TrimFilter(std::string_view text)
	{
		const auto first = text.find_first_not_of(" \t\r\n");
		if (first == text.npos) return {};
		return text.substr(first, text.find_last_not_of(" \t\r\n") - first + 1);
	}

	template<class Add>
	bool ParseTokens(std::string_view text, std::string_view separators, Add add)
	{
		if (text.empty()) return true; // genuinely unrestricted
		for (;;) {
			auto end = text.find_first_of(separators);
			auto token = TrimFilter(text.substr(0, end));
			if (token.empty() || !add(token)) return false;
			if (end == text.npos) return true;
			text.remove_prefix(end + 1);
		}
	}

	inline bool PositiveID(std::string_view text, uint32_t &id)
	{
		const auto end = text.data() + text.size();
		auto result = std::from_chars(text.data(), end, id);
		return result.ec == std::errc{} && result.ptr == end && id != 0;
	}

	inline bool ParseItemFilter(const std::string &text, std::vector<uint32_t> &ids)
	{
		std::vector<uint32_t> parsed;
		if (!ParseTokens(text, ",|", [&](std::string_view token) {
			uint32_t id{};
			if (!PositiveID(token, id)) return false;
			parsed.push_back(id);
			return true;
		})) return false;
		ids.swap(parsed);
		return true;
	}

	// Keep the empty/0/-1 sentinels and serialize resolved short names as zone
	// numbers for the client. A mistyped nonempty list must never mean "all".
	template<class Resolve>
	bool ParseZoneFilter(const std::string &text, Resolve resolve, std::vector<int> &ids, std::string &wire)
	{
		std::vector<int> parsed;
		std::string canonical;
		if (!ParseTokens(text, ";|", [&](std::string_view token) {
			int id{};
			if (token == "0" || token == "-1") {
				if (TrimFilter(text) != token) return false;
				id = token == "0" ? 0 : -1;
			} else {
				uint32_t value{};
				if (token.front() >= '0' && token.front() <= '9') {
					if (!PositiveID(token, value)) return false;
				} else {
					value = resolve(std::string(token));
				}
				if (!value || value > (std::numeric_limits<int>::max)()) return false;
				id = static_cast<int>(value);
			}
			parsed.push_back(id);
			if (!canonical.empty()) canonical += ';';
			canonical += std::to_string(id);
			return true;
		})) return false;
		ids.swap(parsed);
		wire.swap(canonical);
		return true;
	}
}
