#!/usr/bin/env python

from distutils.core import setup
import json

requirements = set()

with open("Pipfile.lock") as pipfile_lock:
	for name, attr in json.load(pipfile_lock)["default"].items():
		if "version" in attr:
			requirements.add("%s%s" % (name, attr.get("version", "")))

setup(
	name="elsawebsite",
	version="2.0",
	description="Install user server",
	author="Vien Van",
	author_email="vien@elsanow.io",
	url="https://gitlab.com/elsacorp/website.git",
	packages=[
		"elsawebsite",
		"zohoelsa"
	],
	package_dir={"": "src"},
	install_requires=list(requirements),
	scripts=["manage.py"]
        )
