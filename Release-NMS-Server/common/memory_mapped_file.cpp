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

#include "memory_mapped_file.h"
#include "eqemu_exception.h"
#include <cerrno>
#include <cstring>
#include <filesystem>
#include <limits>
#ifdef _WINDOWS
#include <windows.h>
#else
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#endif

namespace EQ {
	// Own every resource even if a later step of construction throws. Named
	// files already share pages. An additional named mapping could accidentally
	// attach to an earlier generation of the file.
	struct MemoryMappedFile::Implementation {
		void *view = nullptr;
		size_t length = 0;
#ifdef _WINDOWS
		HANDLE file = INVALID_HANDLE_VALUE;
		HANDLE mapping = nullptr;
		~Implementation() {
			if (view) UnmapViewOfFile(view);
			if (mapping) CloseHandle(mapping);
			if (file != INVALID_HANDLE_VALUE) CloseHandle(file);
		}
#else
		int fd = -1;
		~Implementation() {
			if (view && view != MAP_FAILED) munmap(view, length);
			if (fd >= 0) close(fd);
		}
#endif
	};

	MemoryMappedFile::MemoryMappedFile(std::string filename, uint32 size)
		: MemoryMappedFile(std::move(filename), size, true) {}

	MemoryMappedFile::MemoryMappedFile(std::string filename)
		: MemoryMappedFile(std::move(filename), 0, false) {}

	MemoryMappedFile::MemoryMappedFile(std::string filename, uint32 size, bool create)
		: filename_(std::move(filename)), imp_(std::make_unique<Implementation>())
	{
		uint64 length = uint64(size) + HeaderSize();
		const auto limit = (std::numeric_limits<uint32>::max)();
		if (length > limit) {
			EQ_EXCEPT("Shared Memory", "Shared memory segment exceeds the file format limit");
		}
#ifdef _WINDOWS
		imp_->file = CreateFileW(std::filesystem::path(filename_).c_str(), GENERIC_READ | GENERIC_WRITE,
			FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, create ? CREATE_ALWAYS : OPEN_EXISTING, 0, nullptr);
		if (imp_->file == INVALID_HANDLE_VALUE) {
			EQ_EXCEPT("Shared Memory", "Cannot open " + filename_);
		}
		if (!create) {
			LARGE_INTEGER bytes{};
			if (!GetFileSizeEx(imp_->file, &bytes)) {
				EQ_EXCEPT("Shared Memory", "Cannot size " + filename_);
			}
			length = bytes.QuadPart;
		}
#else
		imp_->fd = open(filename_.c_str(), O_RDWR | (create ? O_CREAT : 0), S_IRUSR | S_IWUSR);
		if (imp_->fd < 0) {
			EQ_EXCEPT("Shared Memory", "Cannot open " + filename_);
		}
		if (create) {
			if (ftruncate(imp_->fd, length) != 0) {
				EQ_EXCEPT("Shared Memory", "Cannot resize " + filename_);
			}
#ifdef __linux__
			// Reserve blocks before touching mmap pages. A sparse file that runs
			// out of space during memset could kill the process with SIGBUS.
			const int error = posix_fallocate(imp_->fd, 0, length);
			if (error && error != EOPNOTSUPP && error != ENOSYS && error != EINVAL) {
				EQ_EXCEPT("Shared Memory", "Cannot allocate " + filename_ + ": " + std::strerror(error));
			}
#endif
		} else {
			struct stat info{};
			if (fstat(imp_->fd, &info)) {
				EQ_EXCEPT("Shared Memory", "Cannot size " + filename_);
			}
			length = info.st_size;
		}
#endif
		if (length < HeaderSize() || length > limit) {
			EQ_EXCEPT("Shared Memory", "Invalid shared memory length for " + filename_);
		}
		imp_->length = static_cast<size_t>(length);
		size_ = static_cast<uint32>(length - HeaderSize());
#ifdef _WINDOWS
		imp_->mapping = CreateFileMappingW(imp_->file, nullptr, PAGE_READWRITE, 0, static_cast<DWORD>(length), nullptr);
		if (!imp_->mapping) {
			EQ_EXCEPT("Shared Memory", "Cannot create mapping for " + filename_);
		}
		imp_->view = MapViewOfFile(imp_->mapping, FILE_MAP_ALL_ACCESS, 0, 0, imp_->length);
		if (!imp_->view) {
#else
		imp_->view = mmap(nullptr, imp_->length, PROT_READ | PROT_WRITE, MAP_SHARED, imp_->fd, 0);
		if (imp_->view == MAP_FAILED) {
#endif
			EQ_EXCEPT("Shared Memory", "Cannot map " + filename_);
		}
		memory_ = static_cast<shared_memory_struct *>(imp_->view);
		if (!create && memory_->size > size_) {
			EQ_EXCEPT("Shared Memory", "Truncated shared memory file " + filename_);
		}
	}

	MemoryMappedFile::~MemoryMappedFile() = default;

	void MemoryMappedFile::Flush()
	{
#ifdef _WINDOWS
		if (!FlushViewOfFile(memory_, imp_->length) || !FlushFileBuffers(imp_->file)) {
#else
		if (msync(memory_, imp_->length, MS_SYNC) || fsync(imp_->fd)) {
#endif
			EQ_EXCEPT("Shared Memory", "Cannot flush " + filename_);
		}
	}

	void MemoryMappedFile::ZeroFile() {
		std::memset(memory_, 0, imp_->length);
		memory_->size = size_;
	}
}
