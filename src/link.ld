/* Copyright (C) 2026 kammoji
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
ENTRY(_start)
SECTIONS {
  . = 0;
  .all : { *(.start) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) . = ALIGN(16); }
  /DISCARD/ : { *(.note*) *(.comment*) *(.eh_frame*) *(.llvm*) }
}
