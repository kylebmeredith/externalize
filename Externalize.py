import os
import json

OP_TABLE_NAME = "table_ops"

project_attributes = [
	"name",
	"folder",
	"realTime"
]

general_attributes = [
  "name",
  "path",
  "type",
  "OPType",
  "family",
	"comment"
]

common_flags = [
	"activeViewer",
	"allowCooking",
	"bypass",
	"cloneImmune",
	"current",
	"display",
	"lock",
	"selected",
	"render",
	"python",
	"showCustomOnly",
	"showDocked",
	"viewer",
	"pickable"
]

# Default values for common flags — only store flags that differ
flag_defaults = {
	"activeViewer": False,
	"allowCooking": True,
	"bypass": False,
	"cloneImmune": False,
	"current": False,
	"display": False,
	"lock": False,
	"selected": False,
	"render": True,
	"python": False,
	"showCustomOnly": False,
	"showDocked": False,
	"viewer": False,
	"pickable": True
}

appearance = [
	"color",
	"nodeHeight",
	"nodeWidth",
	"nodeX",
	"nodeY"
]

class ParameterTracker:
	def __init__(self):
		# Store parameter snapshots for each COMP
		self.param_store = {}
		
	def captureParameters(self, comp):
		"""Capture all parameters of a COMP, including built-in ones"""
		params = {}
		# Get all parameter pages (built-in and custom)
		for page in comp.pages + comp.customPages:
			for par in page.pars:
				# Skip certain parameters that shouldn't trigger dirty state
				if par.name in ['externaltox', 'file']:
					continue
				
				try:
					# Store both the value and expression if it exists
					params[par.name] = {
						'value': par.eval() if par.mode == ParMode.CONSTANT else 0,
						'expr': par.expr if par.expr else None,
						'mode': par.mode
					}
				except:
					continue
		return params
	
	def updateParamStore(self, comp):
		"""Update stored parameters for a COMP"""
		self.param_store[comp.path] = self.captureParameters(comp)
		
	def compareParameters(self, comp):
		if (parent.save.par.Parametertracking.menuIndex == 0):
			return False

		"""Compare current parameters with stored ones"""
		if comp.path not in self.param_store:
			self.updateParamStore(comp)  # Initialize tracking if not already tracking
			return False
			
		stored_params = self.param_store[comp.path]
		current_params = self.captureParameters(comp)
		
		# Check for parameter changes
		for name in current_params:
			if name not in stored_params:
				return True  # New parameter added
				
		for name in stored_params:
			if name not in current_params:
				return True  # Parameter was removed
			
			# track value changes
			if (parent.save.par.Parametertracking.menuIndex == 2):
				# Compare values and expressions
				stored = stored_params[name]
				current = current_params[name]
				
				if stored['value'] != current['value']:
					return True
				if stored['expr'] != current['expr']:
					return True
				if stored['mode'] != current['mode']:
					return True
				
		return False

def safe_relpath(path, start):
	"""
	Robust relative path calculation that handles path normalization
	and different separator formats on the same drive.
	"""
	try:
		# Normalize both paths to handle different separators and redundant components
		norm_path = os.path.normpath(path)
		norm_start = os.path.normpath(start)
		
		# Calculate relative path
		rel_path = os.path.relpath(norm_path, norm_start)
		
		# Normalize the result to ensure consistent separators
		return os.path.normpath(rel_path)
	except (ValueError, OSError):
		# Fallback to absolute path if relative path calculation fails
		return os.path.normpath(path)

class Externalize:
	'''
		The ExternalFiles class is used to handle working with both externalizing files, 
		as well as ingesting files that were previously externalized. This helps
		to minimize the amount of manual work that might need to otherise be used
		for handling external files. 
	'''
	def __init__(self, my_op):
		'''
			Stands in place of an execute dat - ensures all elements start-up correctly

			Notes
			---------

			Args
			---------
			myOp (touchDesignerOperator):
			> the operator that is loading the current extension
					
			Returns
			---------
			none		
		'''

		self.my_op 				= my_op
		self.Flash_duration 	= 10

		self.Defaultcolor		= parent().pars('Defaultcolor*')
		self.Op_finder 			= op('opfind1')
		self.param_tracker = ParameterTracker()
		return
	
	@property
	def get_selected_operator(self):
		return ui.panes.current.owner.currentChild
	
	def Prompt_to_save(self):
		selected_operator = self.get_selected_operator
		if selected_operator == "/": return

		if (selected_operator.family == "COMP"):
			is_externalized = selected_operator.par.externaltox != ''

			if is_externalized:
				selection = ui.messageBox(
					"Save Component", 
					"This component is already externalized. What would you like to do?",
					buttons = ["Cancel", "Save Existing File", "Externalize to Default Folder", "Externalize to Custom Folder"]
				)
			else:
				selection = ui.messageBox(
					"Externalize Component", 
					"Would you like to externalize this component?",
					buttons = ["Cancel", "Externalize to Default Folder", "Externalize to Custom Folder"]
				)
			
			if (selection == 0): return
			if is_externalized and (selection == 1):
				# Save existing external file
				self.Save_over_tox(selected_operator)
				return
			if (selection == 1 if not is_externalized else selection == 2): use_default_path = True
			if (selection == 2 if not is_externalized else selection == 3): use_default_path = False

			self.Save_tox(selected_operator, use_default_path=use_default_path)

		elif (selected_operator.family == "DAT"):
			is_externalized = selected_operator.par.file != ''

			if is_externalized:
				selection = ui.messageBox(
					"Save DAT", 
					"This DAT is already externalized. What would you like to do?",
					buttons = ["Cancel", "Save Existing File", "Externalize to Default Folder", "Externalize to Custom Folder"]
				)
			else:
				selection = ui.messageBox(
					"Externalize DAT", 
					"Would you like to externalize this DAT?",
					buttons = ["Cancel", "Externalize to Default Folder", "Externalize to Custom Folder"]
				)

			if (selection == 0): return
			if is_externalized and (selection == 1):
				# Save existing external file
				selected_operator.save(selected_operator.par.file)
				self.Flash_bg("Bgcolor")
				return
			if (selection == 1 if not is_externalized else selection == 2): use_default_path = True
			if (selection == 2 if not is_externalized else selection == 3): use_default_path = False

			self.Save_dat(selected_operator, use_default_path=use_default_path)

		return
	
	def Is_operator_dirty(self, operator):
		"""Check if operator is dirty either through TD's dirty flag or parameter changes"""
		if operator.dirty:
			return True
		return self.param_tracker.compareParameters(operator)
	
	def Save_all(self):
		children = self.Update_ops_table()
		for op in children:
			if self.Is_operator_dirty(op):
				self.Save_over_tox(op)
		self.Update_ops_table()
		return

	def Save_all_force(self):
		"""
		Save ALL external toxes regardless of dirty state or filter settings.
		Useful for ensuring all external files are up-to-date on disk.
		"""
		saved_count = 0
		error_count = 0

		# Get all operators in the project that have external tox files
		# Bypass the filter and dirty checks entirely
		all_ops = []
		for comp in root.findChildren(type=COMP):
			if comp.par.externaltox.eval() != '':
				# Skip clones
				if self.is_inside_clone(comp) or self.is_clone(comp):
					continue
				all_ops.append(comp)

		print(f"Save_all_force: Found {len(all_ops)} external operators")

		for op in all_ops:
			try:
				self.Save_over_tox(op)
				saved_count += 1
			except Exception as e:
				error_count += 1
				print(f"Error saving {op.path}: {str(e)}")

		# Update the table after saving
		self.Update_ops_table()
		print(f"Save_all_force complete: {saved_count} saved, {error_count} errors")
		return

	def Sync_on_save(self):
		if (not parent().par.Synconsave): return
		self.Save_all()
		return

	def Save_over_tox(self, selected_operator):
		ext_color 				= parent().pars("Extcolor*")
		external_path 			= selected_operator.par.externaltox

		# update custom pars
		self.update_version_pars(selected_operator)

		#save tox
		selected_operator.save(external_path)
		self.Save_tox_json(selected_operator, external_path.eval())

		# set color for COMP
		selected_operator.color = (ext_color[0], ext_color[1], ext_color[2])

		self.Flash_bg("Bgcolor")

		log_msg = f"{selected_operator} saved to {external_path}"
		self.Logtotextport(log_msg)

		# After saving, update the parameter store
		self.param_tracker.updateParamStore(selected_operator)

		return

	def Reload_comp(self, selected_operator):
		selected_operator.par.enableexternaltoxpulse.pulse()
		self.Flash_bg("Bgcolor")
		self.Update_ops_table()
		return
	
	def Get_save_location(self, selected_operator, use_default_path=True, is_tox=True):
		default_folder = parent().par.Defaulttoxfolder.eval() if is_tox else parent().par.Defaultscriptfolder.eval()
		title = "TOX Folder" if is_tox else "Script Folder"

		if use_default_path:
			save_folder = default_folder
			if save_folder == "":
				save_folder = ui.chooseFolder(title=title, start=project.folder)
			
			else:
				if not os.path.isabs(save_folder):
					# Path is relative, join with project folder
					save_folder = os.path.normpath(os.path.join(project.folder, save_folder))

				if not os.path.exists(save_folder):
					save_folder = ui.chooseFolder(title=title, start=project.folder)
		else:
			save_folder = ui.chooseFolder(title=title, start=project.folder)

		if not save_folder:
			return ""
		
		project_folder = os.path.normpath(project.folder)
		if save_folder == project_folder:
			relative_folder = ""
		elif save_folder.startswith(project_folder):
			relative_folder = save_folder[len(project_folder)+1:]
		else:
			# Convert absolute path to relative path from project folder using robust function
			relative_folder = safe_relpath(save_folder, project_folder)

		file_name = f"{selected_operator.name}.tox" if is_tox else f"{selected_operator.name}.py"

		# normalize the path slashes
		save_location = os.path.normpath(os.path.join(relative_folder, file_name))
		return save_location
	
	def Save_dat(self, selected_operator, use_default_path=True):
		file_color 		= parent().pars("Filecolor*")

		save_location = self.Get_save_location(selected_operator, use_default_path, is_tox=False)
		if not save_location: return

		selected_operator.par.file = save_location
		selected_operator.color = (file_color[0], file_color[1], file_color[2])

		selected_operator.save(save_location)
		self.Flash_bg("Bgcolor")

		selected_operator.par.syncfile = True
		selected_operator.save(save_location)

	def Get_par_json(self, par):
		"""Serialize a single parameter to a compact dict"""
		entry = {}
		if par.mode == ParMode.CONSTANT:
			entry["val"] = par.eval()
		elif par.mode == ParMode.EXPRESSION:
			entry["expr"] = par.expr
		elif par.mode == ParMode.BIND:
			entry["bind"] = par.bindExpr
		elif par.mode == ParMode.EXPORT:
			entry["export"] = True
		return entry

	def Get_non_default_pars(self, target_op):
		"""Return only parameters whose value/mode differs from their default"""
		pages = {}
		for page in target_op.customPages:
			pars = {}
			for par in page.pars:
				try:
					entry = self.Get_par_json(par)
					if entry:
						pars[par.name] = entry
				except:
					continue
			if pars:
				pages[page.name] = pars

		for page in target_op.pages:
			pars = {}
			for par in page.pars:
				try:
					# Skip if value matches default and mode is constant (the default mode)
					if par.mode == ParMode.CONSTANT:
						if par.isDefault:
							continue
					elif par.mode == par.defaultMode:
						# Non-constant default mode — check if expression/bind matches default
						if par.mode == ParMode.EXPRESSION and par.expr == par.defaultExpr:
							continue
						if par.mode == ParMode.BIND and par.bindExpr == par.defaultBindExpr:
							continue

					entry = self.Get_par_json(par)
					if entry:
						pars[par.name] = entry
				except:
					continue
			if pars:
				pages[page.name] = pars
		return pages

	def Get_op_json(self, target_op):
		op_json = {}
		if target_op.dock != None:
			op_json["dock"] = target_op.dock.name
		if len(target_op.docked) > 0:
			op_json["docked"] = [o.name for o in target_op.docked]
		if len(target_op.tags) > 0:
			op_json["tags"] = list(target_op.tags)
		op_json["general"] = {f: getattr(target_op, f) for f in general_attributes if hasattr(target_op, f)}

		# Only store flags that differ from defaults
		flags = {}
		for f in common_flags:
			if hasattr(target_op, f):
				val = getattr(target_op, f)
				if val != flag_defaults.get(f):
					flags[f] = val
		if flags:
			op_json["flags"] = flags

		op_json["appearance"] = {f: getattr(target_op, f) for f in appearance if hasattr(target_op, f)}

		inputs = [o.name for o in target_op.inputs]
		if inputs:
			op_json["inputs"] = inputs
		outputs = [o.name for o in target_op.outputs]
		if outputs:
			op_json["outputs"] = outputs

		# Only non-default parameters
		pars = self.Get_non_default_pars(target_op)
		if pars:
			op_json["parameters"] = pars

		if len(target_op.children) > 0:
			op_json["children"] = [self.Get_op_json(c) for c in target_op.children]
		return op_json

	def Save_project_json(self):
		top_level_ops = [op for op in root.ops("*") if op.expose]

		project_json = {}
		project_json["project"] = {f: getattr(project, f) for f in project_attributes if hasattr(project, f)}
		project_json["ops"] = [self.Get_op_json(o) for o in top_level_ops]

		# get the name before the first period
		name = project.name.split(".")[0]
		project_json_path = os.path.join(project.folder, f"{name}.json")
		with open(project_json_path, "w") as f:
			json.dump(project_json, f, indent=2)
		return

	def Save_tox_json(self, selected_operator, tox_path):
		if not parent.save.par.Savecomponentjson: return
		JSONOp = self.Get_op_json(selected_operator)
		# Convert relative path to absolute for file operations
		if not os.path.isabs(tox_path):
			absolute_tox_path = os.path.normpath(os.path.join(project.folder, tox_path))
		else:
			absolute_tox_path = tox_path
		tox_json_path = absolute_tox_path.replace(".tox", ".json")
		with open(tox_json_path, "w") as f:
			json.dump(JSONOp, f, indent=2)
		return

	def Save_tox(self, selected_operator, use_default_path=True):
		save_location = self.Get_save_location(selected_operator, use_default_path, is_tox=True)
		if not save_location: return

		# if it already exists, ask to overwrite
		absolute_path_for_check = os.path.normpath(os.path.join(project.folder, save_location))
		if os.path.exists(absolute_path_for_check):
			confirmation = ui.messageBox(
				"Overwrite External", 
				f'The file {save_location} is already externalized. Would you like to overwrite it?',
				buttons = ["Cancel", "Continue"]
			)
			if (not confirmation): return
		
		# setup our module with the new external tox. If it is in the palette folder, use an expression
		absolute_save_location = os.path.normpath(os.path.join(project.folder, save_location))
		if (absolute_save_location.startswith(app.userPaletteFolder)):
			relative_to_palette = safe_relpath(absolute_save_location, app.userPaletteFolder)
			# Ensure forward slashes for TouchDesigner expressions
			relative_to_palette = relative_to_palette.replace('\\', '/')
			selected_operator.par.externaltox.expr = f"app.userPaletteFolder + '/{relative_to_palette}'"
		else:
			selected_operator.par.externaltox 			= save_location
			
		selected_operator.par.enableexternaltox = parent.save.par.Enableexternaltox
		selected_operator.par.reloadcustom 			= parent.save.par.Reloadcustom
		selected_operator.par.reloadbuiltin			= parent.save.par.Reloadbuiltin
		selected_operator.par.savebackup 				= parent.save.par.Savebackup

		ext_color 		= parent().pars("Extcolor*")
		selected_operator.color 		= (ext_color[0], ext_color[1], ext_color[2])

		# setup about page
		self.custom_page_setup(selected_operator)

		# save our tox
		selected_operator.save(save_location)
		self.Save_tox_json(selected_operator, save_location)
		self.Flash_bg("Bgcolor")

		self.Logtotextport(f'{selected_operator} saved to {save_location}')
		return

	def update_custom_str_par(self, targetOp, par, value, par_label="Temp"):
		if targetOp.par[par] != None:
			targetOp.par[par] = value
		else:
			about_page = targetOp.appendCustomPage("About")
			about_page.appendStr(par, label=par_label)
			targetOp.par[par] = value
			targetOp.par[par].readOnly = True

	def update_version_pars(self, target_op):
		if target_op.par['Toxversion'] == None:
			self.update_custom_str_par(target_op, "Toxversion", "1.0.0", "Tox Version")
		self.update_custom_str_par(target_op, "Tdversion", app.version, "TD Version")
		self.update_custom_str_par(target_op, "Tdbuild", app.build, "TD Build")		

	def custom_page_setup(self, target_op):
		self.update_custom_str_par(target_op, "Toxversion", "0.0.0", "Tox Version")
		self.update_custom_str_par(target_op, "Tdversion", app.version, "TD Version")
		self.update_custom_str_par(target_op, "Tdbuild", app.build, "TD Build")

	def Flash_bg(self, parColors):
		'''
			Used to flash the background of the TD network. 

			Notes
			---------
			This is a simple tool to flash indicator colors in the
			background to help you have some visual confirmation that
			you have in fact externalized a file.

			Args
			---------
			parColors (str):
			> this is the string name to match against the parent's pars()
			> for to pull colors to use for changing the background
					
			Returns
			---------
			none		
		'''
		par_color 			= '{}*'.format(parColors)
		over_ride_color 	= parent().pars(par_color)

		# change background color (0.1, 0.105, 0.12)
		ui.colors['worksheet.bg'] 	= over_ride_color
		delay_script 				= "ui.colors['worksheet.bg'] = args[0]"
		
		# want to change the background color back
		run(delay_script, self.Defaultcolor, delayFrames = self.Flash_duration)		

		return

	def Logtotextport(self, logMsg):
		if parent().par.Logtotextport:
			print(logMsg)
		else:
			pass
		return

	def find_all_dats(self):
		external_dats = []
		exclude_list = [
			'eval', 
			'keyboardin', 
			'opfind', 
			'folder', 
			'examine', 
			'select',
			'udpout',
			'udpin',
			'script',
			'null',
			'info']
		for eachOp in root.findChildren(type=DAT):
			if eachOp.type in exclude_list:
				pass
			
			else:
				if eachOp.par['file'] != '':
					external_dats.append(eachOp)
				else:
					pass
		return external_dats

	def Set_ext_tox_colors(self):
		externalChildren = self.find_external_ops()
		colors = [par.eval() for par in parent().pars('Extcolor*')]
		for eachOp in externalChildren:
			eachOp.color = (colors[0], colors[1], colors[2])
		pass

	def Set_external_file_colors(self):
		'''Sets colors for external files
		'''
		colors = [par.eval() for par in parent().pars('Filecolor*')]

		external_dats = self.find_all_dats()
		for eachDat in external_dats:
			eachDat.color = (colors[0], colors[1], colors[2])
		pass

	def find_external_ops(self):
		'''Returns a list of all external comps
		'''
		children = root.findChildren(type=COMP)
		external_ops = [eachChild for eachChild in children if eachChild.par.externaltox != '']
		return external_ops

	# def is_replicant(self, operator):
		# if

	def is_clone(self, operator):
		if operator.par.clone.eval() or operator.replicator != None:
				# If clone parameter equals the operator's name, it's a master clone - allow it
				if operator.name in str(operator.par.clone.eval()):
						return False
				# Otherwise it's a regular clone
				return True
		return False

	def is_inside_clone(self, operator):
		while operator:
			# Check if operator is a clone
			if operator.par.clone.eval() or operator.replicator != None:
				# If this is a master clone (clone parameter matches its name), allow it
				if operator.name in str(operator.par.clone.eval()):
					operator = operator.parent()
					continue
				return True
			operator = operator.parent()
		return False

	def should_include_operator(self, operator):
		isExternalized = operator.par.externaltox != ''
		if (not isExternalized): return False

		isClone = self.is_inside_clone(operator) or self.is_clone(operator)

		if (isClone): return False

		isDirty = self.Is_operator_dirty(operator)
		if (not isDirty and parent.save.par.Filter): return False

		return True

	def Update_ops_table(self):
		'''Updates table of dirty tox files
		'''
		op(OP_TABLE_NAME).clear()
		op(OP_TABLE_NAME).appendRow(["name", "path", "file", "isDirty"])
		children = [op for op in root.findChildren(type=COMP) if self.should_include_operator(op)]
		for each in children:
			isDirty = self.Is_operator_dirty(each)
			op(OP_TABLE_NAME).appendRow([each.name, each.path, each.par.externaltox, isDirty])
		return children

	def Find_dirty_tox(self):
		'''Finds all dirty comps
		'''
		children = self.Update_ops_table()

		if len(children) > 0:
			op('window1').par.winopen.pulse()

		else:
			return None

	def Open_network_location(self, network_location):
		''' Moves network to save location
		'''
		ui.panes.current.owner = network_location
		ui.panes.current.home()
		print(type(ui.panes.current))

	def Keyboard_input(self, shortcut):
		'''Keyboard input handler
		'''

		match (shortcut):
			case 'ctrl.w':
				self.Prompt_to_save()
			case 'ctrl.shift.w':
				self.Update_ops_table()
				op('window1').par.winopen.pulse()
			case 'ctrl.s':
				self.Sync_on_save()
		return
