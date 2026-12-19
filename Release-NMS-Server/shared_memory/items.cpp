/*	EQEMu: Everquest Server Emulator
	Copyright (C) 2001-2013 EQEMu Development Team (http://eqemulator.net)

	This program is free software; you can redistribute it and/or modify
	it under the terms of the GNU General Public License as published by
	the Free Software Foundation; version 2 of the License.

	This program is distributed in the hope that it will be useful,
	but WITHOUT ANY WARRANTY except by those people which sell it, which
	are required to give you total support for your newly bought product;
	without even the implied warranty of MERCHANTABILITY or FITNESS FOR
	A PARTICULAR PURPOSE. See the GNU General Public License for more details.

	You should have received a copy of the GNU General Public License
	along with this program; if not, write to the Free Software
	Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA 02111-1307 USA
*/

#include "items.h"
#include "../common/global_define.h"
#include "../common/shareddb.h"
#include "../common/ipc_mutex.h"
#include "../common/memory_mapped_file.h"
#include "../common/eqemu_exception.h"
#include "../common/item_data.h"

#include "../common/item_cache.h"

void LoadItems(SharedDatabase *database, const std::string &prefix)
{
	EQ::IPCMutex mutex("items");
	if (!mutex.Lock()) throw std::runtime_error("Cannot lock the item cache");
	if (!database->TransactionBeginStrict().Success()) {
		throw std::runtime_error("Cannot start item snapshot");
	}
	try {
		uint64 rows = 0, highest = 0;
		database->GetItemsCount(rows, highest);
		const auto path = std::filesystem::path(EQEmuConfig::get()->SharedMemDir) / (prefix + "items");
		EQ::ItemCache::Publish(path, rows, highest, [&](uint8 *data, uint32 size, uint32 count, uint32 maximum) {
			database->LoadItems(data, size, count, maximum);
			if (!database->TransactionCommitStrict().Success()) {
				throw std::runtime_error("Failed to finish item snapshot");
			}
		});
		LogInfo("Verified item cache [{}] rows [{}] highest ID [{}] payload [{}] bytes",
			path.string(), rows, highest, EQ::ItemCache::Payload(rows, highest));
	} catch (...) {
		database->TransactionRollbackStrict();
		throw;
	}
}
