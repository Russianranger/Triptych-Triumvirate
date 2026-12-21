#include "../common/seperator.h"
#include "../common/path_manager.h"
#include "../common/strings.h"
#include "client.h"
#include "pathfinder_null.h"
#include "pathfinder_nav_mesh.h"
#include <fmt/format.h>
#include <sys/stat.h>

IPathfinder *IPathfinder::Load(const std::string &zone, int version) {
	struct stat statbuffer;
	std::string navmesh_path = fmt::format("{}/nav/{}.nav", PathManager::Instance()->GetMapsPath(), Strings::ToLower(zone));
	if (stat(navmesh_path.c_str(), &statbuffer) == 0) {
		LogInfo("Loading navigation [{}] for version [{}]", navmesh_path, version);
		return new PathfinderNavmesh(navmesh_path);
	}

	LogWarning("Missing navigation [{}] for version [{}], using direct paths", navmesh_path, version);
	return new PathfinderNull();
}
