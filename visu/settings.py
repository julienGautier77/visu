#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Default ini file of visu (used when no conf / confpath is given).

confVisu.ini is written at run time, so it is not tracked by git :
it is created at first start from the template confVisu-SOURCE.ini.
"""
import pathlib
import shutil

_HERE = pathlib.Path(__file__).parent


def confVisuPath():
    '''return the path of visu/confVisu.ini, creating it from
    confVisu-SOURCE.ini if it does not exist yet'''
    ini = _HERE / 'confVisu.ini'
    source = _HERE / 'confVisu-SOURCE.ini'
    if not ini.exists() and source.exists():
        shutil.copy(source, ini)
        print('first start : %s created from %s' % (ini, source.name))
    return str(ini)
