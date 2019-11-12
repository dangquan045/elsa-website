#!/usr/bin/env python

from setuptools import setup
import json

requirements = set()

with open("Pipfile.lock") as pipfile_lock:
	for name, attr in json.load(pipfile_lock)["default"].items():
		if "version" in attr:
			requirements.add("%s%s" % (name, attr.get("version", "")))

setup(
	name="elsawebsite",
	description="Install user server",
	author="Vien Van",
	author_email="vien@elsanow.io",
	url="https://gitlab.com/elsacorp/website.git",
	packages=[
		"elsawebsite",
		"zohoelsa.migrations",
                "dhl.migrations",
                "api.migrations",
                "influencers.migrations",
	],
	package_dir={"": "src"},
	install_requires=list(requirements),
	scripts=["src/manage.py"]
        )
