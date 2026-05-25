# Subbarao MMV (mopidevim@tifrh.res.in | +91 9550861402)

"""Script to read, process and save the exported plate reader .csv/.txt output (in columns mode) into a .csv file with only the data and processed time column"""

import sys
import re
import numpy as np
import pandas as pd


def main(): 
    
    expected_args_len = 3
    fill_value = None
    
    inputs = sys.argv
    inputs = inputs[:3] if len(inputs) > 3 else inputs + [fill_value] * (3 - len(inputs))
    
    plate_reader_input = inputs[1]
    time_format = inputs[2] or "d"
    print(f"Time axis set to: {time_format}")
    
    df = read_txt_file_SRKlab(plate_reader_input, 96, time_format)

    ext = plate_reader_input.split(".")[-1]
    save_file_name = plate_reader_input.split(f".{ext}")[0] + f"_processed.csv"
    df.to_csv(save_file_name)
    print(f"Processed Output file saved as {save_file_name}")

    
exclude_split = lambda lst,exclude=['',' '] : [i for i in lst if i not in exclude]
dic_items2float = lambda dic : {key: float(val) for key,val in dic.items()}

def list2float(lst):
    new_lst = []
    go_float = True
    for i in lst:
        try: new_i = float(i)
        except: 
            if i == '#SAT': new_i = np.nan
            else: new_i = i; go_float=False
        new_lst.append(new_i)
    dtype = float if go_float==True else object
    return np.array(new_lst,dtype=dtype)


def pd_try_float(df):
    for col in df.columns: 
        try: df[col] = pd.to_numeric(df[col])
        except: None
    return df

def time_converter(time,convert_to='m', time_dict = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}, 
                  time_formats = [r'(?P<d>\d+).(?P<h>\d+):(?P<m>\d+):(?P<s>\d+)',
                                  r'(?P<h>\d+):(?P<m>\d+):(?P<s>\d+)']):
    if not isinstance(time, str): 
        time_formats = sorted(time_formats, key=len, reverse=True)
        return [time_converter(t,convert_to, time_formats=time_formats) for t in time]
    
    for time_format in time_formats:
        splits = re.match(time_format,time)
        if splits: 
            splits = splits.groupdict()
            break
    time = dic_items2float(splits)
    
    time_seconds = 0
    for key,val in time.items(): 
        time_seconds += val * time_dict[key]
    time_converted = time_seconds / time_dict[convert_to]
    return time_converted


def read_txt_file_SRKlab(file,plate_num_wells=96,convert_to='h'):
    """Use this definition for processing data from SpectroMax iD3 (SRK/VA Lab)"""
    expected_length = plate_num_wells + 2

    filedata = open(file,'r',encoding='UTF-16').read()
    data_split = filedata.split('\n')

    data_split = [exclude_split( line.split('\t') ) for line in data_split]
    data_split = [line for line in data_split if len(line)==expected_length]

    data = []
    columns = []
    for iline,line in enumerate(data_split):
        if iline == 0: columns = line
        else: data.append( list2float(line) )
    data = np.array(data)
    
    
    df = pd.DataFrame(data,columns=columns)
    time_axis = columns[0]
    df = df.set_index(time_axis)
    df = pd_try_float(df)
    
    time_axis_label = time_axis+' (%s)'%convert_to
    # df.index = process_time(df.index,convert_to)
    df.index = time_converter(df.index,convert_to)
    df = df.rename_axis(index=time_axis_label)
    return df


if __name__ == "__main__": 
    main()

