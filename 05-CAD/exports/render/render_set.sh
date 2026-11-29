#!/bin/zsh
# Production renders for the ICMEM MD2 paper. Run from 05-CAD/scripts.
B=/Applications/Blender.app/Contents/MacOS/Blender
O=../exports/render
$B -b -P blender_render.py -- --view iso --out $O/machine_iso.png
$B -b -P blender_render.py -- --view iso --out $O/machine_noframe_iso.png --hide frame,guarding
$B -b -P blender_render.py -- --view iso --out $O/machine_exploded_iso.png --exploded sheet1 --hide frame,guarding
$B -b -P blender_render.py -- --view iso --out $O/main_drive_iso.png --only rotor_train,driver_sheave,motor,belt_main_vbelt
$B -b -P blender_render.py -- --view iso_rear --out $O/feed_train_iso.png --only lineshaft,feed_sheave,feed_sheave_ls,flat_pulley_driver,driver_sprocket,countershaft,driven_sprocket,torque_limiter,helical_pinion,auger_shaft,helical_wheel,spur_pinion,feed_auger,auger_trough,feed_roll_shaft_driven,feed_roll_shaft_idler,feed_roll_driven,feed_roll_idler,spur_gear,oneone_gear_driven,oneone_gear_idler,belt_feed_vbelt,belt_chain,hopper
$B -b -P blender_render.py -- --view front --out $O/machine_front.png
$B -b -P blender_render.py -- --view side --out $O/machine_side.png
