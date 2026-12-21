ENTRY(startSong)
SECTIONS {
  . = 0x8074a000;
  .hub : { *(.text*) *(.rodata*) *(.data*) *(.sdata*) *(.bss*) *(.sbss*) }
  /DISCARD/ : { *(.MIPS*) *(.reginfo*) *(.pdr*) *(.comment*) *(.note*) *(.eh_frame*) }
}
