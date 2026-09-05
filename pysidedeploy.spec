[app]

# title of your application
title = taskMy

# project root directory
project_dir = .

# source file entry point path
input_file = main.py

# directory where the executable output is generated
exec_directory = dist/linux

# path to the project file relative to project_dir
project_file = 

# application icon
icon = packaging/linux/icons/hicolor/512x512/apps/taskmy.png

[python]

# python path is supplied by pyside6-deploy
python_path =

# python packages required by pyside6-deploy
packages = Nuitka==4.1.1

# buildozer packages are unused by the linux desktop release
android_packages = 

[qt]

# this application does not use qml
qml_files = 
excluded_qml_plugins = 

# qt modules imported by the desktop shell
modules = Core,Gui,WebChannel,WebEngineWidgets,Widgets

# let pyside6-deploy discover the required qt plugins
plugins =

[android]
wheel_pyside = 
wheel_shiboken = 
plugins = 

[nuitka]
macos.permissions = 

# a single binary is the smallest useful distribution prototype
mode = onefile

# bundle the local vite output and application icons
extra_args = --quiet --include-data-dir=frontend/dist=frontend/dist --include-data-dir=packaging/linux/icons=packaging/linux/icons

[buildozer]
mode = debug
recipe_dir = 
jars_dir = 
ndk_path = 
sdk_path = 
local_libs = 
arch = 
